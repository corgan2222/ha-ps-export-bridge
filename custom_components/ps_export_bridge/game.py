"""GTA VI as a device of its own: the values of a saved game, whichever machine it is played on.

A saved game can be played on the PS5 and on the PC in turn, so its progress belongs to neither of them. The PS5 sends
it with /api/state (the payload's measurement gta6), a PC posts it to GameView (the mod Vice Lights does), and both
fill the same sensors. What counts is what came last from a running game.

One config entry holds it, made by itself with the first values of a PS5 or added by hand for a PC. With the option
"shared" off every machine has a saved game, and so a device, of its own.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry, ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util.hass_dict import HassKey

from .const import CONF_KIND, CONF_PREFIX, CONF_SHARED, DOMAIN, KIND_GAME, PREFIX
from .pc import PC_PREFIX, Pc
from .pc import device as pc_device

_LOGGER = logging.getLogger(__name__)

PC = "pc"
SIGNAL = f"{DOMAIN}_game"
# A PC that sends nothing for so long no longer plays. Vice Lights says something every ten seconds.
SILENT_S = 45
PLAYING, PAUSED, CLOSED = "playing", "paused", "closed"

# What a PC sends besides the progress, by the kind of value.
LIVE: dict[str, type] = {
    "gta6_wanted": float,
    "gta6_health": float,
    "gta6_character": str,
    "gta6_cash": float,
    "gta6_speed": float,
    "gta6_engine": float,
    "gta6_height": float,
    "gta6_rain": float,
    "gta6_snow": float,
    "gta6_time": str,
    "gta6_in_vehicle": bool,
    "gta6_swimming": bool,
    "gta6_parachute": bool,
    "gta6_on_fire": bool,
    "gta6_dead": bool,
    "gta6_paused": bool,
}


def is_game(entry: ConfigEntry) -> bool:
    """Whether the entry is the game's, not a PS5's."""
    return entry.data.get(CONF_KIND) == KIND_GAME


def ps5_entries(hass: HomeAssistant) -> list[ConfigEntry]:
    """The entries that are a PS5."""
    return [e for e in hass.config_entries.async_entries(DOMAIN) if not is_game(e)]


def game_entry(hass: HomeAssistant) -> ConfigEntry | None:
    """The game's entry, once there is one."""
    return next((e for e in hass.config_entries.async_entries(DOMAIN) if is_game(e)), None)


@dataclass
class Slot:
    """One saved game: its values, and the machine they came from."""

    values: dict[str, float] = field(default_factory=dict)
    source: str | None = None


class Game:
    """What is known of the game. There from the start, since a PS5 may send values before the entry is made."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        # By the start of their entity IDs: ps_export_bridge, and one more per machine with saved games of its own.
        self.slots: dict[str, Slot] = {}
        self.live: dict[str, Any] = {}
        self.pc_state = CLOSED
        self.pc = Pc(hass)
        self._seen: dict[str, tuple[str | None, dict[str, float]]] = {}
        self._playing: set[str] = set()  # the PS5s GTA VI runs on
        self._silence: CALLBACK_TYPE | None = None
        self._late = HassJob(self._silent, f"{DOMAIN} silent PC", cancel_on_shutdown=True)
        self._asked = False
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.game")

    async def load(self) -> None:
        """The values as last seen, from before Home Assistant started."""
        for prefix, kept in (await self._store.async_load() or {}).items():
            self.slots[prefix] = Slot(dict(kept["values"]), kept["source"])
        await self.pc.load()

    @callback
    def _kept(self) -> dict[str, Any]:
        return {prefix: {"values": s.values, "source": s.source} for prefix, s in self.slots.items()}

    @property
    def shared(self) -> bool:
        """Whether every machine plays the same saved game."""
        entry = game_entry(self.hass)
        return entry is None or entry.options.get(CONF_SHARED, True)

    def slot_of(self, source: str) -> str:
        """The saved game of a machine: "pc", or a PS5 by the start of its entity IDs."""
        if self.shared:
            return PREFIX
        return PC_PREFIX if source == PC else source

    @property
    def playing_on(self) -> str:
        """Where the game runs now."""
        return PC if self.pc_state != CLOSED else "ps5" if self._playing else "none"

    @callback
    def take(self, source: str, state: str | None, values: dict[str, float]) -> None:
        """Values of a machine; state "ok" means the game runs there. An old copy never replaces newer values: a PS5
        that is only switched on sends its last ones, and one left idle in the game repeats the same."""
        before, self._seen[source] = self._seen.get(source), (state, values)
        slot = self.slots.setdefault(self.slot_of(source), Slot())
        news = state == "ok" and before != (state, values)
        if not values or (slot.values and slot.source != source and not news):
            return
        if slot.source != source or slot.values != {**slot.values, **values}:
            slot.values |= values
            slot.source = source
            self._store.async_delay_save(self._kept, 30)

    @callback
    def hear_ps5(self, prefix: str, state: dict[str, Any] | None) -> None:
        """The answer of a PS5's /api/state, None when it did not answer."""
        readings = (state or {}).get("readings", {})
        found = {k: v for k, v in readings.items() if k.startswith("gta6_")}
        how = found.pop("gta6_state", None)
        found.pop("gta6_installed", None)
        if how == "ok":
            self._playing.add(prefix)
        else:
            self._playing.discard(prefix)
        numbers = {k: v for k, v in found.items() if number(v)}
        self.take(prefix, how, numbers)
        if numbers:
            self.make_entry()
        async_dispatcher_send(self.hass, SIGNAL)

    @callback
    def make_entry(self) -> None:
        """The game's entry comes by itself; once per start, so one the user deletes stays away until then."""
        if not self._asked and game_entry(self.hass) is None:
            self._asked = True
            self.hass.async_create_task(
                self.hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_IMPORT}, data={}),
                f"{DOMAIN} the game's own entry",
            )

    @callback
    def hear_pc(
        self,
        state: str,
        progress: dict[str, float],
        live: dict[str, Any],
        machine: dict[str, float] | None = None,
        model: str | None = None,
        goodbye: bool = True,
    ) -> None:
        """What a PC sent, about the game and about itself."""
        self.pc_state = state
        self.pc.hear(state != CLOSED, machine or {}, model, goodbye)
        self.live = {} if state == CLOSED else {**live, "gta6_paused": state == PAUSED}
        if progress:
            self.take(PC, "ok", progress)
        if self._silence:
            self._silence()
        self._silence = None if state == CLOSED else async_call_later(self.hass, SILENT_S, self._late)
        async_dispatcher_send(self.hass, SIGNAL)

    @callback
    def _silent(self, _now=None) -> None:
        self._silence = None
        self.hear_pc(CLOSED, {}, {}, goodbye=False)

    @callback
    def close(self) -> None:
        """The game's entry is unloaded: nothing more is expected of the PC."""
        if self._silence:
            self._silence()
            self._silent()


DATA_GAME: HassKey[Game] = HassKey(f"{DOMAIN}_game")


def number(value: Any) -> bool:
    """A usable number; JSON knows no others, Python's reader does."""
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def device_of(slot: str) -> dict[str, Any]:
    """The device of a saved game; a dict, as Home Assistant 2026.12 no longer wants a DeviceInfo unpacked."""
    more = "" if slot == PREFIX else f" ({slot.removeprefix(PREFIX + '_').upper()})"
    return {"identifiers": {(DOMAIN, f"gta6_{slot}")}, "name": f"GTA VI{more}", "manufacturer": "Rockstar Games"}


def _start(ps5: ConfigEntry) -> str:
    """What the unique IDs of a PS5's entities begin with."""
    return f"{ps5.unique_id or ps5.entry_id}_{PREFIX}_"


def has_old(hass: HomeAssistant, ps5: ConfigEntry) -> bool:
    """Whether the PS5 still has sensors of the game, from before 0.10.0."""
    entities = er.async_entries_for_config_entry(er.async_get(hass), ps5.entry_id)
    return any(e.unique_id.startswith(f"{_start(ps5)}gta6_") for e in entities)


def adopt(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Before 0.10.0 the game's sensors were the PS5's. They move over with their entity IDs, names and history."""
    game = hass.data[DATA_GAME]
    entities, devices = er.async_get(hass), dr.async_get(hass)
    # The first PS5 first: it has the plain names.
    for ps5 in sorted(ps5_entries(hass), key=lambda e: e.data.get(CONF_PREFIX) != PREFIX):
        slot = game.slot_of(ps5.data.get(CONF_PREFIX) or PREFIX)
        start = _start(ps5)
        for old in er.async_entries_for_config_entry(entities, ps5.entry_id):
            if not old.unique_id.startswith(f"{start}gta6_"):
                continue
            new = f"{slot}_{old.unique_id.removeprefix(start)}"
            if entities.async_get_entity_id(old.domain, DOMAIN, new):
                continue
            device = devices.async_get_or_create(config_entry_id=entry.entry_id, **device_of(slot))
            entities.async_update_entity(
                old.entity_id, config_entry_id=entry.entry_id, device_id=device.id, new_unique_id=new
            )


def forget_unused(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """After the change to one shared saved game: the devices of the others go."""
    if not hass.data[DATA_GAME].shared:
        return
    devices = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if not {(DOMAIN, f"gta6_{PREFIX}"), (DOMAIN, PC_PREFIX)} & device.identifiers:
            devices.async_remove_device(device.id)


class GameEntity(Entity):
    """One value of the game."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, game: Game, slot: str, key: str, name: str, domain: str) -> None:
        self.game = game
        self.slot = slot
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f"{slot}_{key}"
        self.entity_id = f"{domain}.{slot}_{key}"
        self._attr_device_info = DeviceInfo(**device_of(slot))

    async def async_added_to_hass(self) -> None:
        """Follows what the machines send."""
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self.async_write_ha_state))


class LiveEntity(GameEntity):
    """A value there is only while the game runs on a PC."""

    @property
    def available(self) -> bool:
        """The game runs and says it."""
        return self.key in self.game.live


class PcEntity(GameEntity):
    """One value of the PC, named as a PS5's."""

    def __init__(self, game: Game, key: str, name: str, domain: str) -> None:
        super().__init__(game, PC_PREFIX, key, name, domain)
        self._attr_device_info = pc_device(game)


class GameView(HomeAssistantView):
    """/api/ps_export_bridge/game: a PC sends what happens in GTA VI, with a login of Home Assistant.

    GET answers {"api": 1, "ready": whether the game's entry is set up}. POST takes
    {"state": "playing" | "paused" | "closed", "progress": {"gta6_overall": 12.1}, "live": {"gta6_wanted": 2},
    "machine": {"model": "...", "fps": 97, "cpu_load": 31}};
    all but the state may be left out, and values this version does not know are ignored.
    """

    url = f"/api/{DOMAIN}/game"
    name = f"api:{DOMAIN}:game"
    requires_auth = True

    def __init__(self, hass: HomeAssistant, progress: frozenset[str], machine: frozenset[str]) -> None:
        self.hass = hass
        self._progress = progress
        self._machine = machine

    def _ready(self) -> bool:
        entry = game_entry(self.hass)
        return entry is not None and entry.state is ConfigEntryState.LOADED

    async def get(self, request: web.Request) -> web.Response:
        """Whether a PC may send."""
        return self.json({"api": 1, "ready": self._ready()})

    async def post(self, request: web.Request) -> web.Response:
        """What happens in the game."""
        if not self._ready():
            return self.json_message("GTA VI is not set up in PS Export Bridge", 409)
        try:
            data = await request.json()
        except ValueError:
            data = None
        if not isinstance(data, dict) or data.get("state") not in (PLAYING, PAUSED, CLOSED):
            return self.json_message("state must be playing, paused or closed", 400)
        progress, live, machine = (data.get(part, {}) for part in ("progress", "live", "machine"))
        if not all(isinstance(part, dict) for part in (progress, live, machine)):
            return self.json_message("progress, live and machine must be objects", 400)
        model = machine.get("model")

        def fits(key: str, value: Any) -> bool:
            kind = LIVE.get(key)
            if kind is float:
                return number(value)
            return kind is not None and isinstance(value, kind) and (kind is bool or len(value) <= 40)

        self.hass.data[DATA_GAME].hear_pc(
            data["state"],
            {k: v for k, v in progress.items() if k in self._progress and number(v)},
            {k: v for k, v in live.items() if fits(k, v)},
            {k: v for k, v in machine.items() if k in self._machine and number(v)},
            model[:100] if isinstance(model, str) else None,
        )
        return self.json({"ok": True})
