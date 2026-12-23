"""The direct way's pictures, with the entity IDs and attributes the payload sends over MQTT:

- image.ps_export_bridge_game_<key>: each game Home Assistant gets (/api/ha/games), its icon from Sony's servers when
the payload
  knows it, else from the console;
- image.ps_export_bridge_game_art: the running game's art;
- image.ps_export_bridge_trophy_icon: the newest trophy's icon;
- image.ps_export_bridge_trophy_history_1 to _10: the latest trophies, newest first.

A PC has the first two for GTA VI: image.ps_export_bridge_pc_game_art and image.ps_export_bridge_pc_game_gta6.
"""

from __future__ import annotations

from typing import Any

import aiohttp
from homeassistant.components.image import Image, ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import Ps5ConfigEntry
from .const import PREFIX, WEB_PORT
from .coordinator import headers
from .entity import device_info, prefix_of
from .game import DATA_GAME, PC, SIGNAL, Game, PcEntity, is_game, ps5_entries
from .pc import NAME, Picture, hosts

HISTORY_SLOTS = 10
# Answers in a row a game must be missing from the payload's list before its entity goes (one answer a minute).
GONE_AFTER = 3


async def async_setup_entry(hass: HomeAssistant, entry: Ps5ConfigEntry, add: AddEntitiesCallback) -> None:
    """The PC's, or a PS5's: only for the direct way; games that appear later are added then."""
    if is_game(entry):
        game, made, picture = hass.data[DATA_GAME], [], Picture(hass)

        @callback
        def look() -> None:
            if game.pc.last_played and not made:
                made.extend(kind(hass, game, picture) for kind in (PcArt, PcGame))
                add(made)

        look()
        entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL, look))
        return
    data = entry.runtime_data
    if data.coordinator is None:
        return
    base = f"http://{entry.data['host']}:{WEB_PORT}"
    add(
        [
            UrlImage(hass, data.coordinator, entry, "game_art", "Game art", lambda d: _art(base, d)),
            UrlImage(
                hass,
                data.extras,
                entry,
                "trophy_icon",
                "Last trophy icon",
                _last_icon(base),
                lambda d: d.get("last_trophy") or {},
            ),
        ]
    )
    add(
        UrlImage(
            hass,
            data.extras,
            entry,
            f"trophy_history_{slot}",
            f"Trophy history {slot}",
            _history_url(base, slot),
            _history_item(slot),
        )
        for slot in range(1, HISTORY_SLOTS + 1)
    )
    screenshot = ScreenshotImage(hass, data.captures, entry)
    screenshot._path = (data.captures.data or {}).get("newest_screenshot")
    add([screenshot])
    games = data.games
    registry = er.async_get(hass)
    start = f"{entry.unique_id or entry.entry_id}_{PREFIX}_game_"
    known: set[str] = set()
    missed: dict[str, int] = {}

    @callback
    def _sync() -> None:
        """Adds the games that are new in the payload's list and removes those that left it. A game is removed only
        after it was missing from GONE_AFTER answers in a row that held games, so a PS5 that is off, a payload that
        just started and a single short answer cost nothing. Without this a removed game stayed as "Game <key>"."""
        listed = games.data or {}
        fresh = [key for key in listed if key not in known]
        known.update(fresh)
        if fresh:
            add(GameImage(hass, games, entry, key) for key in fresh)
        if not games.last_update_success or not listed:
            return
        # The registry holds the games of earlier runs too, which no entity of this run stands for.
        kept = {
            e.unique_id[len(start) :]: e.entity_id
            for e in er.async_entries_for_config_entry(registry, entry.entry_id)
            if e.domain == "image" and e.unique_id.startswith(start)
        }
        for key, entity_id in kept.items():
            if key in listed or key == "art":  # image.<prefix>_game_art is the running game's art, not a game
                missed.pop(key, None)
                continue
            missed[key] = missed.get(key, 0) + 1
            if missed[key] >= GONE_AFTER:
                missed.pop(key)
                known.discard(key)
                registry.async_remove(entity_id)

    _sync()
    entry.async_on_unload(games.async_add_listener(_sync))


def _art(base: str, state: dict[str, Any]) -> str | None:
    readings = state.get("readings") or {}
    game_id = readings.get("game_id")
    # The shrunk JPEG MQTT sends (some 20 KB), not the console's own PNG of several megabytes.
    return f"{base}/api/game-art-mqtt/{game_id}" if readings.get("game_running") and game_id else None


def _last_icon(base: str):
    def url(data: dict[str, Any]) -> str | None:
        last = data.get("last_trophy") or {}
        # The address changes with the trophy, so Home Assistant fetches the new icon.
        return f"{base}/api/last-trophy/icon?{last.get('trophy_set', '')}-{last.get('trophy_id', '')}" if last else None

    return url


def _history_item(slot: int):
    def item(data: dict[str, Any]) -> dict[str, Any]:
        history = data.get("history") or []
        return history[slot - 1] if len(history) >= slot and history[slot - 1].get("trophy") else {"trophy": None}

    return item


def _history_url(base: str, slot: int):
    def url(data: dict[str, Any]) -> str | None:
        h = _history_item(slot)(data)
        return (
            f"{base}/api/trophy-icon/{h['trophy_set']}/{h['trophy_id']}"
            if h.get("trophy_set") and h.get("trophy_id") is not None
            else None
        )

    return url


class ConsoleImage(ImageEntity):
    """A picture that may come from the payload's web API: those requests carry the token, which the payload takes as
    the
    login when its web page has a password. Pictures from elsewhere (Sony's servers) load as usual."""

    _host: str

    async def async_image(self) -> bytes | None:
        url = self.image_url
        if self._cached_image or not url or not url.startswith(f"http://{self._host}:{WEB_PORT}/"):
            return await super().async_image()
        try:
            async with async_get_clientsession(self.hass).get(
                url, headers=headers(self._host), timeout=aiohttp.ClientTimeout(total=10)
            ) as answer:
                if answer.status != 200:
                    return None
                content = await answer.read()
                content_type = answer.headers.get("Content-Type", "image/jpeg").split(";")[0]
        except (aiohttp.ClientError, TimeoutError):
            return None
        self._cached_image = Image(content_type, content)
        self._attr_content_type = content_type
        return content


class UrlImage(CoordinatorEntity, ConsoleImage):
    """A picture the payload serves, its address from a coordinator's data; attributes from it too."""

    _attr_has_entity_name = True

    def __init__(self, hass: HomeAssistant, coordinator, entry, key: str, name: str, url, attributes=None) -> None:
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, hass)
        self._url_of, self._attributes_of = url, attributes
        self._host = entry.data["host"]
        self._attr_name = name
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{PREFIX}_{key}"
        self.entity_id = f"image.{prefix_of(entry)}_{key}"
        self._attr_device_info = device_info(entry, entry.data["host"], entry.runtime_data.coordinator)
        self._url: str | None = None
        self._attr_image_last_updated = dt_util.utcnow()

    @callback
    def _handle_coordinator_update(self) -> None:
        # A new address is a new picture: the kept bytes go, and the state (the time of the last change) moves, so
        # the frontend loads it. Done here, before the state is written; image_url alone is read too late for that.
        url = self._url_of(self.coordinator.data or {})
        if url != self._url:
            self._url = url
            self._cached_image = None
            self._attr_image_last_updated = dt_util.utcnow()
        super()._handle_coordinator_update()

    @property
    def image_url(self) -> str | None:
        return self._url_of(self.coordinator.data or {})

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return self._attributes_of(self.coordinator.data or {}) if self._attributes_of else None


class GameImage(CoordinatorEntity, ConsoleImage):
    """One game."""

    _attr_has_entity_name = True
    # A game's trophy list alone can exceed the recorder's 16 KB; the cards read it from the state.
    _unrecorded_attributes = frozenset({"trophy_list"})

    def __init__(self, hass: HomeAssistant, coordinator, entry, key: str) -> None:
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, hass)
        self._key = key
        self._host = entry.data["host"]
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{PREFIX}_game_{key}"
        self.entity_id = f"image.{prefix_of(entry)}_game_{key}"
        self._attr_device_info = device_info(entry, entry.data["host"], entry.runtime_data.coordinator)
        self._url: str | None = None
        self._attr_image_last_updated = dt_util.utcnow()

    @property
    def _attrs(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(self._key, {})

    @property
    def name(self) -> str:
        return f"Game {self._attrs.get('name') or self._key}"

    @property
    def available(self) -> bool:
        # A game stays while the console is off, as its MQTT entity does.
        return bool(self._attrs) or self._url is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return self._attrs

    def _address(self) -> str:
        a = self._attrs
        console_key = (a.get("title_id") or a.get("set") or self._key).upper()
        return a.get("icon_url") or f"http://{self.coordinator.host}:{WEB_PORT}/api/game-icon/{console_key}"

    @callback
    def _handle_coordinator_update(self) -> None:
        url = self._address()
        if url != self._url:
            if self._url is not None:  # the first address is no change
                self._cached_image = None
                self._attr_image_last_updated = dt_util.utcnow()
            self._url = url
        super()._handle_coordinator_update()

    @property
    def image_url(self) -> str | None:
        if self._url is None:
            self._url = self._address()
        return self._url


class ScreenshotImage(CoordinatorEntity, ImageEntity):
    """image.ps_export_bridge_screenshot: the newest screenshot, fetched from the media server with the token, as MQTT's
    image.ps5_screenshot shows it."""

    _attr_has_entity_name = True
    _attr_name = "Latest screenshot"
    _attr_content_type = "image/jpeg"

    def __init__(self, hass: HomeAssistant, coordinator, entry) -> None:
        CoordinatorEntity.__init__(self, coordinator)
        ImageEntity.__init__(self, hass)
        self._console = entry.runtime_data.console
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{PREFIX}_screenshot"
        self.entity_id = f"image.{prefix_of(entry)}_screenshot"
        self._attr_device_info = device_info(entry, entry.data["host"], entry.runtime_data.coordinator)
        self._path: str | None = None
        self._bytes: bytes | None = None
        self._attr_image_last_updated = dt_util.utcnow()

    @property
    def available(self) -> bool:
        return self._bytes is not None or bool((self.coordinator.data or {}).get("newest_screenshot"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        return {
            "file": (data.get("newest_screenshot") or "").rsplit("/", 1)[-1],
            "title_id": data.get("newest_screenshot_title_id"),
            "taken": dt_util.utc_from_timestamp(data["newest_screenshot_time"]).isoformat()
            if data.get("newest_screenshot_time")
            else None,
        }

    @callback
    def _handle_coordinator_update(self) -> None:
        path = (self.coordinator.data or {}).get("newest_screenshot")
        if path and path != self._path:
            self._path, self._bytes = path, None
            self._attr_image_last_updated = dt_util.utcnow()
        super()._handle_coordinator_update()

    async def async_image(self) -> bytes | None:
        if self._bytes is None and self._path:
            try:
                async with async_get_clientsession(self.hass).get(
                    f"{self._console.base}/media/file/{self._path}",
                    headers=self._console.headers,
                    timeout=aiohttp.ClientTimeout(total=20),
                ) as answer:
                    if answer.status == 200:
                        self._bytes = await answer.read()
            except (aiohttp.ClientError, TimeoutError):
                return None
        return self._bytes


class PcArt(PcEntity, ImageEntity):
    """The game's picture while it runs on a PC."""

    _attr_content_type = "image/jpeg"

    def __init__(self, hass: HomeAssistant, game: Game, picture: Picture, key="game_art", name="Game art") -> None:
        PcEntity.__init__(self, game, key, name, "image")
        ImageEntity.__init__(self, hass)
        self._picture = picture
        self._attr_image_last_updated = dt_util.utcnow()

    async def async_image(self) -> bytes | None:
        return await self._picture.get(hosts(ps5_entries(self.hass)))


class PcGame(PcArt):
    """GTA VI on the PC as one of the games: for the tables of games, and as the one played last."""

    def __init__(self, hass: HomeAssistant, game: Game, picture: Picture) -> None:
        super().__init__(hass, game, picture, "game_gta6", f"Game {NAME}")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        pc, slot = self.game.pc, self.game.slots.get(self.game.slot_of(PC))
        return {
            "name": NAME,
            "platform": "PC",
            "played_hours": slot.values.get("gta6_play_time") if slot else None,
            "sessions": pc.sessions,
            "last_played": pc.last_played.isoformat(timespec="seconds") if pc.last_played else None,
        }
