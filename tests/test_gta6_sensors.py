"""The direct way's GTA VI sensors: made only when the payload sends the values, named as over MQTT."""

from types import SimpleNamespace

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ps_export_bridge import sensor
from custom_components.ps_export_bridge.const import DOMAIN

# The members of /api/state's "readings" as a payload 0.49.0 sent them with GTA VI running.
GTA6 = {
    "gta6_state": "ok",
    "gta6_overall": 12.12,
    "gta6_story": 15.84,
    "gta6_optional_tasks": 25,
    "gta6_gang_operations": 1,
    "gta6_robberies": 0.07,
    "gta6_activities": 10.94,
    "gta6_discovery": 14.5,
    "gta6_vehicles": 17,
    "gta6_weapons": 14,
    "gta6_animals": 7,
    "gta6_play_time": 11.7,
    "gta6_money_earned": 12779,
}


async def _sensors(hass: HomeAssistant, readings: dict) -> dict[str, sensor.Ps5Sensor]:
    """What sensor.async_setup_entry adds for a console on the direct way with these readings."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id="5f3a9c21", data={"host": "192.0.2.10", "prefix": DOMAIN})
    entry.add_to_hass(hass)
    coordinator = SimpleNamespace(data={"console": {}, "readings": readings}, host="192.0.2.10")
    entry.runtime_data = SimpleNamespace(
        coordinator=coordinator,
        captures=SimpleNamespace(data={}),
        extras=SimpleNamespace(data={}),
        games=None,
        account=None,
    )
    added: list = []
    await sensor.async_setup_entry(hass, entry, lambda entities: added.extend(entities))
    return {e.entity_id: e for e in added if isinstance(e, sensor.Ps5Sensor)}


async def test_gta6_sensors_with_the_measurement_on(hass: HomeAssistant) -> None:
    made = await _sensors(hass, {"temperature": 61.0, **GTA6})
    values = {key: made[f"sensor.{DOMAIN}_{key}"].native_value for key in GTA6 if key != "gta6_state"}
    assert values == {key: value for key, value in GTA6.items() if key != "gta6_state"}
    assert len(values) == 12
    assert made[f"sensor.{DOMAIN}_gta6_overall"].native_unit_of_measurement == "%"
    assert made[f"sensor.{DOMAIN}_gta6_play_time"].native_unit_of_measurement == "h"


async def test_gta6_sensors_follow_the_payload(hass: HomeAssistant) -> None:
    """A later answer changes the value; a value the payload sends as null reads as unknown."""
    made = await _sensors(hass, dict(GTA6))
    overall = made[f"sensor.{DOMAIN}_gta6_overall"]
    overall.coordinator.data["readings"].update({"gta6_overall": 12.93, "gta6_play_time": None})
    assert overall.native_value == 12.93
    assert made[f"sensor.{DOMAIN}_gta6_play_time"].native_value is None


async def test_no_gta6_sensors_without_the_measurement(hass: HomeAssistant) -> None:
    made = await _sensors(hass, {"temperature": 61.0})
    assert f"sensor.{DOMAIN}_temperature" in made
    assert not [entity_id for entity_id in made if "gta6" in entity_id]


async def test_gta6_detail_sensors_with_both_measurements_on(hass: HomeAssistant) -> None:
    """The other 29 lines of the checklist come with the payload's measurement gta6_details."""
    details = {r.key: n for n, r in enumerate(sensor.GTA6_DETAIL_READINGS)}
    made = await _sensors(hass, {**GTA6, **details})
    assert len(details) == 29
    assert {key: made[f"sensor.{DOMAIN}_{key}"].native_value for key in details} == details
    assert made[f"sensor.{DOMAIN}_gta6_narcotics_fenced"].native_unit_of_measurement == "$"
    assert made[f"sensor.{DOMAIN}_gta6_flamingos_or_playlists_1"].native_unit_of_measurement == "%"
    assert made[f"sensor.{DOMAIN}_gta6_stunts"].name == "GTA VI - Stunts (of 300)"


async def test_no_gta6_detail_sensors_with_the_basic_values_only(hass: HomeAssistant) -> None:
    made = await _sensors(hass, dict(GTA6))
    assert f"sensor.{DOMAIN}_gta6_overall" in made
    assert f"sensor.{DOMAIN}_gta6_bank_jobs" not in made


async def test_gta6_detail_sensors_of_one_group_only(hass: HomeAssistant) -> None:
    """With one group switched on, only that group's lines become sensors."""
    made = await _sensors(hass, {**GTA6, "gta6_stunts": 2, "gta6_hoops": 1})
    assert made[f"sensor.{DOMAIN}_gta6_stunts"].native_value == 2
    assert made[f"sensor.{DOMAIN}_gta6_overall"].name == "GTA VI - Completion"
    assert f"sensor.{DOMAIN}_gta6_bank_jobs" not in made
