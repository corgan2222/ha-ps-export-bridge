"""The console's live values as sensors, for the direct way. Their entity IDs are those the payload gives over MQTT, so
the cards work the same either way."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import (
    PERCENTAGE,
    UnitOfFrequency,
    UnitOfInformation,
    UnitOfLength,
    UnitOfPower,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Ps5ConfigEntry
from .const import PREFIX
from .entity import Ps5Entity, device_info, prefix_of
from .game import DATA_GAME, PC, SIGNAL, Game, GameEntity, LiveEntity, PcEntity, is_game
from .pc import NAME, PC_PREFIX


@dataclass(frozen=True)
class Reading:
    key: str
    name: str
    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    icon: str | None = None
    numeric: bool = True


TEMP = (UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE)
READINGS = [
    Reading("temperature", "Temperature", *TEMP),
    Reading("temp_cpu", "CPU temperature", *TEMP),
    Reading("temp_soc_max", "SoC temperature (hottest)", *TEMP),
    Reading("temp_soc_avg", "SoC temperature (average)", *TEMP),
    Reading("cpu_frequency", "CPU clock", UnitOfFrequency.MEGAHERTZ, SensorDeviceClass.FREQUENCY),
    Reading("power", "Power", UnitOfPower.WATT, SensorDeviceClass.POWER),
    Reading("gpu_power", "GPU power", UnitOfPower.WATT, SensorDeviceClass.POWER),
    Reading("fan", "Fan", PERCENTAGE, icon="mdi:fan"),
    Reading("cpu_load", "CPU load", PERCENTAGE, icon="mdi:cpu-64-bit"),
    Reading("gpu_clock", "GPU clock", UnitOfFrequency.MEGAHERTZ, SensorDeviceClass.FREQUENCY),
    Reading("fps", "Frame rate", "fps", icon="mdi:speedometer"),
    Reading("play_run", "Playing for", UnitOfTime.MINUTES, SensorDeviceClass.DURATION),
    Reading("play_today", "Played today", UnitOfTime.MINUTES, SensorDeviceClass.DURATION),
    Reading("play_total", "Played in total", UnitOfTime.HOURS, SensorDeviceClass.DURATION),
    Reading("uptime", "Uptime", UnitOfTime.SECONDS, SensorDeviceClass.DURATION),
    Reading("free_space", "Free space", UnitOfInformation.GIGABYTES, SensorDeviceClass.DATA_SIZE),
    Reading("free_ext", "Free space (extended storage)", UnitOfInformation.GIGABYTES, SensorDeviceClass.DATA_SIZE),
    Reading("free_usb", "Free space (USB)", UnitOfInformation.GIGABYTES, SensorDeviceClass.DATA_SIZE),
    Reading("game", "Game", icon="mdi:gamepad-variant", numeric=False),
    Reading("game_id", "Game title ID", icon="mdi:identifier", numeric=False),
    Reading("ip_address", "IP address", icon="mdi:ip-network", numeric=False),
]
# GTA VI's completion, on the game's own device (game.py): a PS5 sends it with its measurement "gta6" on, a PC with
# Vice Lights.
GTA6_READINGS = [
    Reading("gta6_overall", "Completion", PERCENTAGE, icon="mdi:progress-check"),
    Reading("gta6_story", "Story", PERCENTAGE, icon="mdi:book-open-variant"),
    Reading("gta6_optional_tasks", "Optional tasks (of 100)", icon="mdi:checkbox-marked-outline"),
    Reading("gta6_gang_operations", "Gang operations (of 39)", icon="mdi:account-group"),
    Reading("gta6_robberies", "Robberies and fencing", PERCENTAGE, icon="mdi:safe"),
    Reading("gta6_activities", "Activities and collecting", PERCENTAGE, icon="mdi:map-marker-star"),
    Reading("gta6_discovery", "Discovery", PERCENTAGE, icon="mdi:compass"),
    Reading("gta6_vehicles", "Vehicles (of 200)", icon="mdi:car-sports"),
    Reading("gta6_weapons", "Weapons (of 50)", icon="mdi:pistol"),
    Reading("gta6_animals", "Animals (of 100)", icon="mdi:paw"),
    Reading("gta6_play_time", "Play time", UnitOfTime.HOURS, SensorDeviceClass.DURATION),
    Reading("gta6_money_earned", "Money earned", "$", icon="mdi:cash-multiple"),
]
# The other 29 lines of the checklist: each group has a switch of its own on the payload (payload 0.50.0).
GTA6_DETAIL_READINGS = [
    Reading("gta6_bank_jobs", "Bank jobs (of 22)", icon="mdi:map-marker-star"),
    Reading("gta6_payday_loans", "Payday loan jobs (of 7)", icon="mdi:map-marker-star"),
    Reading("gta6_smash_n_grabs", "Smash 'n' grabs (of 34)", icon="mdi:map-marker-star"),
    Reading("gta6_stick_ups", "Stick ups (of 50)", icon="mdi:map-marker-star"),
    Reading("gta6_narcotics_fenced", "Narcotics fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_jewelry_fenced", "Jewelry fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_marked_bills_fenced", "Marked bills fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_vaults", "Vaults hit (of 8)", icon="mdi:map-marker-star"),
    Reading("gta6_vehicles_fenced", "Vehicles fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_kenton_sets", "Kenton sets (of 5)", icon="mdi:map-marker-star"),
    Reading("gta6_card_sets", "Collectible card sets (of 15)", icon="mdi:map-marker-star"),
    Reading("gta6_waink", "WAiNK locations (of 100)", icon="mdi:map-marker-star"),
    Reading("gta6_underwater", "Underwater discoveries (of 33)", icon="mdi:map-marker-star"),
    Reading("gta6_magazines", "Magazines, books and comics (of 30)", icon="mdi:map-marker-star"),
    Reading("gta6_meditation", "Meditation spots (of 15)", icon="mdi:map-marker-star"),
    Reading(
        "gta6_flamingos_or_playlists_1",
        "Cocaine flamingos or unique playlists (1)",
        PERCENTAGE,
        icon="mdi:map-marker-star",
    ),
    Reading(
        "gta6_flamingos_or_playlists_2",
        "Cocaine flamingos or unique playlists (2)",
        PERCENTAGE,
        icon="mdi:map-marker-star",
    ),
    Reading("gta6_styles", "Discovered styles (of 70)", icon="mdi:map-marker-star"),
    Reading("gta6_races", "Unique races won (of 30)", icon="mdi:map-marker-star"),
    Reading("gta6_race_challenges", "Race challenge gold medals (of 10)", icon="mdi:map-marker-star"),
    Reading("gta6_shooting_ranges", "Shooting range gold medals (of 42)", icon="mdi:map-marker-star"),
    Reading("gta6_video_games", "Video games played (of 4)", icon="mdi:map-marker-star"),
    Reading("gta6_pool", "Pool opponents defeated (of 5)", icon="mdi:map-marker-star"),
    Reading("gta6_mini_golf", "Mini golf locations (of 2)", icon="mdi:map-marker-star"),
    Reading("gta6_hoops", "Basketball hoops (of 90)", icon="mdi:map-marker-star"),
    Reading("gta6_drone_trials", "Drone time trials (of 42)", icon="mdi:map-marker-star"),
    Reading("gta6_stunts", "Stunts (of 300)", icon="mdi:map-marker-star"),
    Reading("gta6_challenges", "Challenges (of 70)", icon="mdi:map-marker-star"),
    Reading("gta6_bret_decks", "Bret's target decks (of 15)", icon="mdi:map-marker-star"),
]
PROGRESS = {r.key: r for r in GTA6_READINGS + GTA6_DETAIL_READINGS}
# What a PC tells while GTA VI runs on it.
LIVE_READINGS = [
    Reading("gta6_wanted", "Wanted level", icon="mdi:star"),
    Reading("gta6_health", "Health", PERCENTAGE, icon="mdi:heart"),
    Reading("gta6_character", "Character", icon="mdi:account", numeric=False),
    Reading("gta6_cash", "Cash", "$", icon="mdi:cash"),
    Reading("gta6_speed", "Speed", UnitOfSpeed.KILOMETERS_PER_HOUR, SensorDeviceClass.SPEED),
    Reading("gta6_engine", "Engine condition", PERCENTAGE, icon="mdi:engine"),
    Reading("gta6_height", "Height above ground", UnitOfLength.METERS, SensorDeviceClass.DISTANCE),
    Reading("gta6_rain", "Rain", PERCENTAGE, icon="mdi:weather-rainy"),
    Reading("gta6_snow", "Snow", PERCENTAGE, icon="mdi:weather-snowy"),
    Reading("gta6_time", "Time of day", icon="mdi:clock-outline", numeric=False),
]
# The drive's size goes along as the attribute "total", as over MQTT.
TOTALS = {"free_space": "size_space", "free_ext": "size_ext", "free_usb": "size_usb"}
# What the PC may tell of itself: a PS5's values. The play time is counted here.
PLAY_TIME = {"play_run", "play_today", "play_total"}
MACHINE = {r.key: r for r in READINGS if r.numeric and r.key not in PLAY_TIME}
MACHINE_KEYS = frozenset({*MACHINE, *TOTALS.values()})


async def async_setup_entry(hass: HomeAssistant, entry: Ps5ConfigEntry, add: AddEntitiesCallback) -> None:
    """The game's values, or for a PS5 on the direct way its own."""
    if is_game(entry):
        _setup_game(hass, entry, add)
        return
    data = entry.runtime_data
    add([CapturesSensor(data.captures, entry)])
    if data.coordinator is not None:
        add(Ps5Sensor(data.coordinator, entry, r) for r in READINGS)
        add(
            [
                ExtrasSensor(
                    data.extras, entry, "last_trophy", "Last trophy", "last_trophy", "trophy", None, "mdi:trophy-award"
                ),
                ExtrasSensor(
                    data.extras,
                    entry,
                    "trophy_progress",
                    "Trophy progress",
                    "game_trophies",
                    "progress",
                    PERCENTAGE,
                    "mdi:trophy-outline",
                ),
            ]
        )
        if data.games is not None:
            add([TrophyGamesSensor(data.games, entry)])
    if data.account is not None:
        add([AccountSensor(data.account, entry)])


def _setup_game(hass: HomeAssistant, entry: Ps5ConfigEntry, add: AddEntitiesCallback) -> None:
    """A sensor for each value a machine sent once, now or later."""
    game = hass.data[DATA_GAME]
    registry = er.async_get(hass)
    known = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    made: set[tuple[str, str]] = set()

    @callback
    def look() -> None:
        new: list[GameEntity] = []
        for slot in {PREFIX} if game.shared else {PREFIX, *game.slots}:
            values = game.slots[slot].values if slot in game.slots else {}
            for key, reading in PROGRESS.items():
                if (key in values or f"{slot}_{key}" in known) and (slot, key) not in made:
                    made.add((slot, key))
                    new.append(ProgressSensor(game, slot, reading))
        slot = game.slot_of(PC)
        for reading in LIVE_READINGS:
            if (reading.key in game.live or f"{slot}_{reading.key}" in known) and (slot, reading.key) not in made:
                made.add((slot, reading.key))
                new.append(LiveSensor(game, slot, reading))
        if game.pc.last_played:
            for key, pc_reading in ((r.key, r) for r in READINGS):
                if key in MACHINE:
                    wanted = key in game.pc.readings or f"{PC_PREFIX}_{key}" in known
                else:
                    wanted = key == "game" or key in PLAY_TIME
                if wanted and (PC, key) not in made:
                    made.add((PC, key))
                    new.append(PcSensor(game, pc_reading))
        if new:
            add(new)

    add([PlayingOn(game)])
    look()
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL, look))


class GameSensor(GameEntity, SensorEntity):
    """What the game's sensors share."""

    def __init__(self, game: Game, slot: str, reading: Reading) -> None:
        super().__init__(game, slot, reading.key, reading.name, "sensor")
        self._attr_native_unit_of_measurement = reading.unit
        self._attr_device_class = reading.device_class
        self._attr_icon = reading.icon
        if reading.numeric:
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if reading.key == "gta6_character":
            self._attr_translation_key = reading.key
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = ["jason", "lucia", "other"]


class ProgressSensor(GameSensor):
    """One line of the progress. Keeps its last value while the game is closed."""

    @property
    def native_value(self) -> float | None:
        kept = self.game.slots.get(self.slot)
        return kept.values.get(self.key) if kept else None


class LiveSensor(LiveEntity, GameSensor):
    """What happens in the game right now."""

    @property
    def native_value(self) -> Any:
        return self.game.live.get(self.key)


class PcSensor(PcEntity, SensorEntity):
    """One value of the PC."""

    def __init__(self, game: Game, reading: Reading) -> None:
        super().__init__(game, reading.key, reading.name, "sensor")
        self._attr_native_unit_of_measurement = reading.unit
        self._attr_device_class = reading.device_class
        self._attr_icon = reading.icon
        if reading.numeric:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def available(self) -> bool:
        """What the PC measures is there only while the game runs."""
        return self.key not in MACHINE or self.key in self.game.pc.readings

    @property
    def native_value(self) -> Any:
        pc = self.game.pc
        if self.key == "game":
            return NAME if pc.running else None
        if self.key == "play_run":
            return pc.minutes_run
        if self.key == "play_today":
            return pc.minutes_today
        if self.key == "play_total":  # as the game counts it for the saved game
            slot = self.game.slots.get(self.game.slot_of(PC))
            return slot.values.get("gta6_play_time") if slot else None
        return pc.readings.get(self.key)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        total = self.game.pc.readings.get(TOTALS.get(self.key, ""))
        return {"total": total} if total else None


class PlayingOn(GameEntity, SensorEntity):
    """The machine GTA VI runs on."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_translation_key = "gta6_playing_on"
    _attr_icon = "mdi:controller"

    def __init__(self, game: Game) -> None:
        super().__init__(game, PREFIX, "gta6_playing_on", "Playing on", "sensor")
        self._attr_options = ["ps5", PC, "none"]

    @property
    def native_value(self) -> str:
        return self.game.playing_on


class Ps5Sensor(Ps5Entity, SensorEntity):
    """One reading of /api/state."""

    def __init__(self, coordinator, entry, reading: Reading) -> None:
        super().__init__(coordinator, entry, reading.key, reading.name, "sensor")
        self._reading = reading
        self._attr_native_unit_of_measurement = reading.unit
        self._attr_device_class = reading.device_class
        self._attr_icon = reading.icon
        if reading.numeric:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> Any:
        return self.readings.get(self._reading.key)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        total = TOTALS.get(self._reading.key)
        return {"total": self.readings.get(total)} if total and self.readings.get(total) is not None else None


class AccountSensor(SensorEntity):
    """sensor.ps5_psn_account: the trophy level, the rest as attributes, as the payload sends it over MQTT."""

    _attr_has_entity_name = True
    _attr_name = "PSN account"
    _attr_icon = "mdi:sony-playstation"
    _attr_should_poll = False  # the coordinator's listener writes the state
    # Up to some thousand trophy sets: kept on the state for the cards, not in the recorder (16 KB limit).
    _unrecorded_attributes = frozenset({"sets"})

    def __init__(self, account, entry) -> None:
        self._account = account
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{PREFIX}_psn_account"
        self.entity_id = f"sensor.{prefix_of(entry)}_psn_account"
        self._attr_device_info = device_info(entry, entry.data["host"], entry.runtime_data.coordinator)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._account.async_add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return self._account.last_update_success and bool(self._account.data)

    @property
    def native_value(self) -> Any:
        return (self._account.data or {}).get("level")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = dict(self._account.data or {})
        data.pop("level", None)
        data.pop("ok", None)
        data.pop("error", None)
        return data


class CapturesSensor(Ps5Entity, SensorEntity):
    """How many screenshots and videos the console keeps (both ways); the newest of each as attributes."""

    _attr_icon = "mdi:image-multiple"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator, entry, "captures", "Captures", "sensor")

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data or {}
        return data.get("screenshots", 0) + data.get("videos", 0) if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return dict(self.coordinator.data or {})


class ExtrasSensor(Ps5Entity, SensorEntity):
    """The newest trophy (value: its name) or the running game's progress (value: percent), as over MQTT."""

    def __init__(
        self, coordinator, entry, key: str, name: str, field: str, value: str, unit: str | None, icon: str
    ) -> None:
        super().__init__(coordinator, entry, key, name, "sensor")
        self._field, self._value = field, value
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        if unit:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def _payload(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(self._field) or {}

    @property
    def native_value(self) -> Any:
        return self._payload.get(self._value)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return self._payload


class TrophyGamesSensor(SensorEntity):
    """sensor.ps5_trophy_games: the games Home Assistant gets, their count as the value, as over MQTT."""

    _attr_has_entity_name = True
    _attr_name = "Trophy games"
    _attr_icon = "mdi:trophy-variant"
    _attr_should_poll = False  # the coordinator's listener writes the state
    _unrecorded_attributes = frozenset({"games"})  # every game's attributes: far above the recorder's 16 KB

    def __init__(self, games, entry) -> None:
        self._games = games
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{PREFIX}_trophy_games"
        self.entity_id = f"sensor.{prefix_of(entry)}_trophy_games"
        self._attr_device_info = device_info(entry, entry.data["host"], entry.runtime_data.coordinator)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._games.async_add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> int:
        return len(self._games.data or {})

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"games": list((self._games.data or {}).values())}
