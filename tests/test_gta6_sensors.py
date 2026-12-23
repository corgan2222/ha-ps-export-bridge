"""GTA VI's own device: filled by a PS5 and by a PC, and the sensors a PS5 had before move to it."""

from collections.abc import Generator
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.ps_export_bridge import sensor
from custom_components.ps_export_bridge.const import DOMAIN
from custom_components.ps_export_bridge.game import DATA_GAME

# The members of /api/state's "readings" as a payload 0.49.0 sent them with GTA VI running.
GTA6 = {
    "gta6_state": "ok",
    "gta6_installed": True,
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
OVERALL = "sensor.ps_export_bridge_gta6_overall"
PLAYING_ON = "sensor.ps_export_bridge_gta6_playing_on"
URL = "/api/ps_export_bridge/game"


@pytest.fixture(autouse=True)
def skip_dependencies(hass: HomeAssistant) -> None:
    """As in conftest.py, but http is there for real: the PC talks to it."""
    hass.config.components.update({"ffmpeg", "frontend", "media_source"})


class Ps5:
    """Answers in place of a PS5; None: it is off."""

    readings: dict | None = None

    async def get_json(self, _hass, _host, path, _timeout=10):
        if path != "/api/state" or self.readings is None:
            raise UpdateFailed("off")
        return {"console": {"id": "5f3a9c21"}, "readings": dict(self.readings)}


@pytest.fixture(autouse=True)
def no_setup() -> Generator[Ps5]:
    """In place of conftest.py's: the entries are set up for real, only the network is not there."""
    ps5 = Ps5()
    base = "custom_components.ps_export_bridge"

    async def nothing(*_args, **_more) -> None:
        return None

    with (
        patch(f"{base}._serve_cards", nothing),
        patch(f"{base}._offer_relay", nothing),
        patch(f"{base}.coordinator.get_json", ps5.get_json),
        patch(f"{base}.PLATFORMS", ["sensor", "binary_sensor"]),
        patch(f"{base}.AccountCoordinator.async_refresh", nothing),
        patch(f"{base}.CapturesCoordinator._async_update_data", side_effect=UpdateFailed("off")),
    ):
        yield ps5


async def _add(hass: HomeAssistant, entry: MockConfigEntry) -> MockConfigEntry:
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "http", {})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _ps5(console_id: str = "5f3a9c21", **more) -> MockConfigEntry:
    data = {"host": "192.0.2.10", "port": 9162, "token": "t", "console_id": console_id, "direct": True, **more}
    return MockConfigEntry(domain=DOMAIN, version=2, unique_id=console_id, data=data)


def _game(**options) -> MockConfigEntry:
    return MockConfigEntry(domain=DOMAIN, version=2, unique_id="gta6", data={"kind": "game"}, options=options)


async def _ask(hass: HomeAssistant, seconds: int = 11) -> None:
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


def _state(hass: HomeAssistant, entity_id: str) -> str | None:
    state = hass.states.get(entity_id)
    return state.state if state else None


async def test_a_ps5_makes_the_device(hass: HomeAssistant, no_setup: Ps5) -> None:
    """The first values make the game's entry; the sensors follow, and keep their values when the PS5 goes off."""
    no_setup.readings = {"temperature": 61.0, **GTA6}
    await _add(hass, _ps5())
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.data.get("kind") == "game"]
    assert [e.title for e in entries] == ["GTA VI"]
    for key, value in GTA6.items():
        if key not in ("gta6_state", "gta6_installed"):
            assert float(_state(hass, f"sensor.{DOMAIN}_{key}")) == value
    assert hass.states.get(OVERALL).attributes["unit_of_measurement"] == "%"
    assert hass.states.get(OVERALL).name == "GTA VI Completion"
    assert _state(hass, "sensor.ps_export_bridge_temperature") == "61.0"
    assert _state(hass, PLAYING_ON) == "ps5"
    assert _state(hass, f"sensor.{DOMAIN}_gta6_bank_jobs") is None  # its group is off
    assert _state(hass, f"sensor.{DOMAIN}_gta6_wanted") is None  # only a PC tells it

    no_setup.readings["gta6_stunts"] = 2  # switched on later: no reload needed
    await _ask(hass)
    assert _state(hass, f"sensor.{DOMAIN}_gta6_stunts") == "2"

    no_setup.readings = None
    await _ask(hass, 30)
    assert _state(hass, "sensor.ps_export_bridge_temperature") == "unavailable"
    assert (_state(hass, OVERALL), _state(hass, PLAYING_ON)) == ("12.12", "none")


async def test_no_device_without_the_measurement(hass: HomeAssistant, no_setup: Ps5) -> None:
    no_setup.readings = {"temperature": 61.0, "gta6_installed": True}
    await _add(hass, _ps5())
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_the_sensors_of_the_ps5_move(hass: HomeAssistant) -> None:
    """From before 0.10.0: same entity ID, also one the user chose, on the new device, though the PS5 is off."""
    ps5 = _ps5(prefix=DOMAIN)
    ps5.add_to_hass(hass)
    registry = er.async_get(hass)
    for key in ("gta6_overall", "gta6_stunts", "temperature"):
        registry.async_get_or_create(
            "sensor", DOMAIN, f"5f3a9c21_{DOMAIN}_{key}", config_entry=ps5, suggested_object_id=f"{DOMAIN}_{key}"
        )
    registry.async_update_entity(f"sensor.{DOMAIN}_gta6_stunts", new_entity_id="sensor.my_stunts")
    assert await async_setup_component(hass, "http", {})
    assert await hass.config_entries.async_setup(ps5.entry_id)  # makes the game's entry by itself
    await hass.async_block_till_done()
    [game] = [e for e in hass.config_entries.async_entries(DOMAIN) if e.data.get("kind") == "game"]
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), game.entry_id)
    assert device.name == "GTA VI"
    for entity_id in (OVERALL, "sensor.my_stunts"):
        moved = registry.async_get(entity_id)
        assert (moved.config_entry_id, moved.device_id) == (game.entry_id, device.id)
        assert _state(hass, entity_id) == "unknown"
    assert registry.async_get(f"sensor.{DOMAIN}_temperature").config_entry_id == ps5.entry_id


async def test_a_pc_sends(hass: HomeAssistant, hass_client, hass_client_no_auth) -> None:
    await _add(hass, _game(shared=True))
    assert (await (await hass_client_no_auth()).post(URL, json={"state": "playing"})).status == 401
    client = await hass_client()
    assert await (await client.get(URL)).json() == {"api": 1, "ready": True}
    live = {"gta6_wanted": 3, "gta6_character": "lucia", "gta6_in_vehicle": True, "gta6_speed": "fast", "else": 1}
    answer = await client.post(
        URL, json={"state": "playing", "progress": {"gta6_overall": 12.5, "other": 1}, "live": live}
    )
    assert answer.status == 200
    await hass.async_block_till_done()
    assert (_state(hass, OVERALL), _state(hass, PLAYING_ON)) == ("12.5", "pc")
    assert _state(hass, f"sensor.{DOMAIN}_gta6_wanted") == "3"
    assert _state(hass, f"sensor.{DOMAIN}_gta6_character") == "lucia"
    assert _state(hass, f"binary_sensor.{DOMAIN}_gta6_in_vehicle") == "on"
    assert _state(hass, f"binary_sensor.{DOMAIN}_gta6_paused") == "off"
    assert _state(hass, f"sensor.{DOMAIN}_gta6_speed") is None  # not a number
    assert "other" not in hass.data[DATA_GAME].slots[DOMAIN].values

    for wrong in ("text", [], {"state": "?"}, {"state": "playing", "live": []}):
        assert (await client.post(URL, json=wrong)).status == 400

    await _ask(hass, 60)  # nothing more came: the PC crashed, or its network is gone
    assert (_state(hass, OVERALL), _state(hass, PLAYING_ON)) == ("12.5", "none")
    assert _state(hass, f"sensor.{DOMAIN}_gta6_wanted") == "unavailable"


async def test_not_ready_without_the_entry(hass: HomeAssistant, hass_client, no_setup: Ps5) -> None:
    await _add(hass, _ps5())
    client = await hass_client()
    assert await (await client.get(URL)).json() == {"api": 1, "ready": False}
    assert (await client.post(URL, json={"state": "playing"})).status == 409


async def test_the_newest_values_win(hass: HomeAssistant, no_setup: Ps5) -> None:
    await _add(hass, _game(shared=True))
    game = hass.data[DATA_GAME]
    overall = lambda: game.slots[DOMAIN].values["gta6_overall"]  # noqa: E731
    game.take(DOMAIN, "ok", {"gta6_overall": 10, "gta6_stunts": 1})
    game.take("pc", "ok", {"gta6_overall": 11})
    assert game.slots[DOMAIN].values == {"gta6_overall": 11, "gta6_stunts": 1}
    game.take(DOMAIN, "ok", {"gta6_overall": 10, "gta6_stunts": 1})  # left idle on the PS5: nothing new
    game.take(DOMAIN, "saved", {"gta6_overall": 10, "gta6_stunts": 1})  # only switched on
    game.take(DOMAIN, "loading", {"gta6_overall": 10, "gta6_stunts": 1})
    assert overall() == 11
    game.take(DOMAIN, "ok", {"gta6_overall": 11.5, "gta6_stunts": 1})  # played on
    assert overall() == 11.5
    game.take(DOMAIN, "saved", {"gta6_overall": 11.6})  # its own last ones, which Home Assistant missed
    assert overall() == 11.6


async def test_saved_games_apart(hass: HomeAssistant) -> None:
    """Every machine has a device then; shared again, only one is left."""
    entry = await _add(hass, _game(shared=False))
    game = hass.data[DATA_GAME]
    game.take(DOMAIN, "ok", {"gta6_overall": 10})
    game.hear_pc("playing", {"gta6_overall": 50}, {"gta6_wanted": 1})
    await hass.async_block_till_done()
    assert (_state(hass, OVERALL), _state(hass, f"sensor.{DOMAIN}_pc_gta6_overall")) == ("10", "50")
    assert _state(hass, f"sensor.{DOMAIN}_pc_gta6_wanted") == "1"
    devices = dr.async_get(hass)
    names = lambda: {d.name for d in dr.async_entries_for_config_entry(devices, entry.entry_id)}  # noqa: E731
    assert names() == {"GTA VI", "GTA VI (PC)", "PC"}
    hass.config_entries.async_update_entry(entry, options={"shared": True})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert names() == {"GTA VI", "PC"}
    assert _state(hass, f"sensor.{DOMAIN}_pc_gta6_overall") is None


async def test_values_outlast_a_restart(hass: HomeAssistant, hass_storage) -> None:
    hass_storage[f"{DOMAIN}.game"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.game",
        "data": {DOMAIN: {"values": {"gta6_overall": 33.3}, "source": "pc"}},
    }
    await _add(hass, _game(shared=True))
    assert _state(hass, OVERALL) == "33.3"
    hass.data[DATA_GAME].take("pc", "ok", {"gta6_overall": 34})
    await _ask(hass, 40)
    assert hass_storage[f"{DOMAIN}.game"]["data"][DOMAIN]["values"] == {"gta6_overall": 34}


def test_every_line_of_the_checklist() -> None:
    assert len(sensor.PROGRESS) == 41


async def test_the_pc_has_the_entities_of_a_ps5(hass: HomeAssistant, freezer) -> None:
    """The cards find a machine by binary_sensor.<prefix>_game_running and read the rest beside it."""
    await _add(hass, _game(shared=True))
    game = hass.data[DATA_GAME]
    pc = f"{DOMAIN}_pc"
    assert _state(hass, f"binary_sensor.{pc}_game_running") is None  # no PC so far
    machine = {"fps": 97, "free_space": 300, "size_space": 1000}
    said = ("playing", {"gta6_play_time": 11.7}, {}, machine, "A graphics card")
    game.hear_pc(*said)
    await hass.async_block_till_done()
    assert _state(hass, f"binary_sensor.{pc}_game_running") == "on"
    assert _state(hass, f"sensor.{pc}_game") == "Grand Theft Auto VI"
    assert (_state(hass, f"sensor.{pc}_fps"), _state(hass, f"sensor.{pc}_play_total")) == ("97", "11.7")
    assert hass.states.get(f"sensor.{pc}_free_space").attributes["total"] == 1000
    assert _state(hass, f"sensor.{pc}_temperature") is None  # this PC does not tell it
    device_id = er.async_get(hass).async_get(f"sensor.{pc}_fps").device_id
    device = dr.async_get(hass).async_get(device_id)
    assert (device.name, device.model) == ("PC", "A graphics card")

    for _ in range(4):
        freezer.tick(60)
        game.hear_pc(*said)
    await hass.async_block_till_done()
    assert (_state(hass, f"sensor.{pc}_play_run"), _state(hass, f"sensor.{pc}_play_today")) == ("4", "4")
    game.hear_pc("closed", {}, {})
    await hass.async_block_till_done()
    assert _state(hass, f"binary_sensor.{pc}_game_running") == "off"
    assert (_state(hass, f"sensor.{pc}_fps"), _state(hass, f"sensor.{pc}_game")) == ("unavailable", "unknown")
    assert _state(hass, f"sensor.{pc}_play_today") == "4"
    game.hear_pc(*said)  # started again: a new run, the day goes on
    assert (game.pc.minutes_run, game.pc.minutes_today, game.pc.sessions) == (0, 4, 2)


async def test_the_pc_after_a_restart(hass: HomeAssistant, hass_storage, freezer) -> None:
    """The entities are there without a word from the PC, and a run goes on over a short silence."""
    now = dt_util.utcnow()
    kept = {
        "started": (now - timedelta(minutes=30)).isoformat(),
        "last_played": (now - timedelta(minutes=2)).isoformat(),
        "sessions": 3,
        "model": "A graphics card",
        "day": dt_util.as_local(now).date().isoformat(),
        "today": 600.0,
    }
    hass_storage[f"{DOMAIN}.pc"] = {"version": 1, "minor_version": 1, "key": f"{DOMAIN}.pc", "data": kept}
    await _add(hass, _game(shared=True))
    assert _state(hass, f"binary_sensor.{DOMAIN}_pc_game_running") == "off"
    game = hass.data[DATA_GAME]
    game.hear_pc("playing", {}, {})
    assert (game.pc.minutes_run, game.pc.minutes_today, game.pc.sessions) == (30, 12, 3)


async def test_a_pc_tells_about_itself(hass: HomeAssistant, hass_client) -> None:
    """Only numbers this version knows get in."""
    await _add(hass, _game(shared=True))
    client = await hass_client()
    machine = {"model": "x" * 300, "fps": 60, "power": "a lot", "cpu_load": True, "unheard_of": 1}
    answer = await client.post(URL, json={"state": "playing", "machine": machine})
    assert answer.status == 200
    pc = hass.data[DATA_GAME].pc
    assert (pc.readings, len(pc.model)) == ({"fps": 60}, 100)
    assert (await client.post(URL, json={"state": "playing", "machine": []})).status == 400
