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
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Ps5ConfigEntry
from .const import PREFIX
from .entity import Ps5Entity, device_info, prefix_of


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
# GTA VI's completion: only when the payload sends it (its measurement "gta6" is on). Names as over MQTT.
GTA6_READINGS = [
    Reading("gta6_overall", "GTA VI - Completion", PERCENTAGE, icon="mdi:progress-check"),
    Reading("gta6_story", "GTA VI - Story", PERCENTAGE, icon="mdi:book-open-variant"),
    Reading("gta6_optional_tasks", "GTA VI - Optional tasks (of 100)", icon="mdi:checkbox-marked-outline"),
    Reading("gta6_gang_operations", "GTA VI - Gang operations (of 39)", icon="mdi:account-group"),
    Reading("gta6_robberies", "GTA VI - Robberies and fencing", PERCENTAGE, icon="mdi:safe"),
    Reading("gta6_activities", "GTA VI - Activities and collecting", PERCENTAGE, icon="mdi:map-marker-star"),
    Reading("gta6_discovery", "GTA VI - Discovery", PERCENTAGE, icon="mdi:compass"),
    Reading("gta6_vehicles", "GTA VI - Vehicles (of 200)", icon="mdi:car-sports"),
    Reading("gta6_weapons", "GTA VI - Weapons (of 50)", icon="mdi:pistol"),
    Reading("gta6_animals", "GTA VI - Animals (of 100)", icon="mdi:paw"),
    Reading("gta6_play_time", "GTA VI - Play time", UnitOfTime.HOURS, SensorDeviceClass.DURATION),
    Reading("gta6_money_earned", "GTA VI - Money earned", "$", icon="mdi:cash-multiple"),
]
# The other 29 lines of the checklist: each group has a switch of its own on the payload (payload 0.50.0).
GTA6_DETAIL_READINGS = [
    Reading("gta6_bank_jobs", "GTA VI - Bank jobs (of 22)", icon="mdi:map-marker-star"),
    Reading("gta6_payday_loans", "GTA VI - Payday loan jobs (of 7)", icon="mdi:map-marker-star"),
    Reading("gta6_smash_n_grabs", "GTA VI - Smash 'n' grabs (of 34)", icon="mdi:map-marker-star"),
    Reading("gta6_stick_ups", "GTA VI - Stick ups (of 50)", icon="mdi:map-marker-star"),
    Reading("gta6_narcotics_fenced", "GTA VI - Narcotics fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_jewelry_fenced", "GTA VI - Jewelry fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_marked_bills_fenced", "GTA VI - Marked bills fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_vaults", "GTA VI - Vaults hit (of 8)", icon="mdi:map-marker-star"),
    Reading("gta6_vehicles_fenced", "GTA VI - Vehicles fenced", "$", icon="mdi:cash-multiple"),
    Reading("gta6_kenton_sets", "GTA VI - Kenton sets (of 5)", icon="mdi:map-marker-star"),
    Reading("gta6_card_sets", "GTA VI - Collectible card sets (of 15)", icon="mdi:map-marker-star"),
    Reading("gta6_waink", "GTA VI - WAiNK locations (of 100)", icon="mdi:map-marker-star"),
    Reading("gta6_underwater", "GTA VI - Underwater discoveries (of 33)", icon="mdi:map-marker-star"),
    Reading("gta6_magazines", "GTA VI - Magazines, books and comics (of 30)", icon="mdi:map-marker-star"),
    Reading("gta6_meditation", "GTA VI - Meditation spots (of 15)", icon="mdi:map-marker-star"),
    Reading(
        "gta6_flamingos_or_playlists_1",
        "GTA VI - Cocaine flamingos or unique playlists (1)",
        PERCENTAGE,
        icon="mdi:map-marker-star",
    ),
    Reading(
        "gta6_flamingos_or_playlists_2",
        "GTA VI - Cocaine flamingos or unique playlists (2)",
        PERCENTAGE,
        icon="mdi:map-marker-star",
    ),
    Reading("gta6_styles", "GTA VI - Discovered styles (of 70)", icon="mdi:map-marker-star"),
    Reading("gta6_races", "GTA VI - Unique races won (of 30)", icon="mdi:map-marker-star"),
    Reading("gta6_race_challenges", "GTA VI - Race challenge gold medals (of 10)", icon="mdi:map-marker-star"),
    Reading("gta6_shooting_ranges", "GTA VI - Shooting range gold medals (of 42)", icon="mdi:map-marker-star"),
    Reading("gta6_video_games", "GTA VI - Video games played (of 4)", icon="mdi:map-marker-star"),
    Reading("gta6_pool", "GTA VI - Pool opponents defeated (of 5)", icon="mdi:map-marker-star"),
    Reading("gta6_mini_golf", "GTA VI - Mini golf locations (of 2)", icon="mdi:map-marker-star"),
    Reading("gta6_hoops", "GTA VI - Basketball hoops (of 90)", icon="mdi:map-marker-star"),
    Reading("gta6_drone_trials", "GTA VI - Drone time trials (of 42)", icon="mdi:map-marker-star"),
    Reading("gta6_stunts", "GTA VI - Stunts (of 300)", icon="mdi:map-marker-star"),
    Reading("gta6_challenges", "GTA VI - Challenges (of 70)", icon="mdi:map-marker-star"),
    Reading("gta6_bret_decks", "GTA VI - Bret's target decks (of 15)", icon="mdi:map-marker-star"),
]
# The drive's size goes along as the attribute "total", as over MQTT.
TOTALS = {"free_space": "size_space", "free_ext": "size_ext", "free_usb": "size_usb"}


async def async_setup_entry(hass: HomeAssistant, entry: Ps5ConfigEntry, add: AddEntitiesCallback) -> None:
    """Only for the direct way."""
    data = entry.runtime_data
    add([CapturesSensor(data.captures, entry)])
    if data.coordinator is not None:
        add(Ps5Sensor(data.coordinator, entry, r) for r in READINGS)
        # A GTA VI sensor is made when the payload sends its value: the measurement "gta6" for the first twelve, a
        # group's own switch for the other lines. Read once: after turning one on, reload the integration.
        sent = (data.coordinator.data or {}).get("readings", {})
        add(Ps5Sensor(data.coordinator, entry, r) for r in GTA6_READINGS + GTA6_DETAIL_READINGS if r.key in sent)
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
