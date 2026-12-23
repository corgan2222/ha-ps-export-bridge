"""Whether a game runs, for the direct way (binary_sensor.ps_export_bridge_game_running, like
binary_sensor.ps5_game_running over MQTT), and what is so or not so in GTA VI on a PC (game.py)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Ps5ConfigEntry
from .entity import Ps5Entity
from .game import DATA_GAME, PC, SIGNAL, Game, LiveEntity, PcEntity, is_game


async def async_setup_entry(hass: HomeAssistant, entry: Ps5ConfigEntry, add: AddEntitiesCallback) -> None:
    """The game's values, or for a PS5 on the direct way whether a game runs."""
    if is_game(entry):
        game, made, runs = hass.data[DATA_GAME], [], []

        @callback
        def look() -> None:
            # Made once a PC has sent something: without one they would never have a value.
            if game.live and not made:
                made.extend(GameState(game, *state) for state in STATES)
                add(made)
            if game.pc.last_played and not runs:
                runs.append(PcRunning(game))
                add(runs)

        look()
        entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL, look))
        return
    coordinator = entry.runtime_data.coordinator
    if coordinator is not None:
        add([GameRunning(coordinator, entry)])


# Key, name and icon.
STATES = [
    ("gta6_in_vehicle", "In a vehicle", "mdi:car"),
    ("gta6_swimming", "Swimming", "mdi:swim"),
    ("gta6_parachute", "Parachute", "mdi:parachute"),
    ("gta6_on_fire", "On fire", "mdi:fire"),
    ("gta6_dead", "Dead", "mdi:skull"),
    ("gta6_paused", "Paused", "mdi:pause"),
]


class GameState(LiveEntity, BinarySensorEntity):
    """Something that is so, or not, in the game right now."""

    def __init__(self, game: Game, key: str, name: str, icon: str) -> None:
        super().__init__(game, game.slot_of(PC), key, name, "binary_sensor")
        self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        return self.game.live.get(self.key)


class PcRunning(PcEntity, BinarySensorEntity):
    """On while GTA VI runs on the PC."""

    _attr_icon = "mdi:gamepad-variant"

    def __init__(self, game: Game) -> None:
        super().__init__(game, "game_running", "Game running", "binary_sensor")

    @property
    def is_on(self) -> bool:
        return self.game.pc.running


class GameRunning(Ps5Entity, BinarySensorEntity):
    """On while a game runs."""

    _attr_icon = "mdi:gamepad-variant"

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator, entry, "game_running", "Game running", "binary_sensor")

    @property
    def is_on(self) -> bool | None:
        return self.readings.get("game_running")
