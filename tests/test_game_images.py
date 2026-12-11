"""A game that left the payload's list loses its entity, instead of staying as "Game <key>"."""

from types import SimpleNamespace

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ps_export_bridge import image
from custom_components.ps_export_bridge.const import DOMAIN

LISTED = {"ppsa38500": {"name": "Grand Theft Auto VI"}}


async def _setup(hass: HomeAssistant, games: SimpleNamespace):
    """image.async_setup_entry for a console whose registry holds a listed game, a game of an earlier run that is no
    longer listed, and the running game's art. Returns (registry, the listener of the games list)."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id="5f3a9c21", data={"host": "192.0.2.10", "prefix": DOMAIN})
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    for key in ("ppsa38500", "cusa00556", "art"):
        registry.async_get_or_create("image", DOMAIN, f"5f3a9c21_{DOMAIN}_game_{key}", config_entry=entry)
    listeners = []
    games.async_add_listener = lambda update: listeners.append(update) or (lambda: None)
    games.host = "192.0.2.10"
    coordinator = SimpleNamespace(data={"console": {}, "readings": {}}, host="192.0.2.10")
    entry.runtime_data = SimpleNamespace(
        coordinator=coordinator,
        extras=SimpleNamespace(data={}),
        captures=SimpleNamespace(data={}),
        games=games,
        console=None,
    )
    await image.async_setup_entry(hass, entry, lambda entities: list(entities))
    return registry, listeners[0]


def _games(registry: er.EntityRegistry) -> set[str]:
    return {e.unique_id.rsplit("_game_", 1)[1] for e in registry.entities.values() if "_game_" in e.unique_id}


async def test_a_game_that_left_the_list_is_removed(hass: HomeAssistant) -> None:
    registry, update = await _setup(hass, SimpleNamespace(data=dict(LISTED), last_update_success=True))
    assert _games(registry) == {"ppsa38500", "cusa00556", "art"}  # the first answer alone removes nothing
    for _ in range(image.GONE_AFTER - 2):
        update()
    assert "cusa00556" in _games(registry)
    update()
    assert _games(registry) == {"ppsa38500", "art"}


async def test_a_game_that_comes_back_in_time_stays(hass: HomeAssistant) -> None:
    games = SimpleNamespace(data=dict(LISTED), last_update_success=True)
    registry, update = await _setup(hass, games)
    games.data = {**LISTED, "cusa00556": {"name": "The Last of Us Remastered"}}
    update()
    games.data = dict(LISTED)
    for _ in range(image.GONE_AFTER - 1):
        update()
    assert "cusa00556" in _games(registry)


async def test_no_answer_and_an_empty_list_remove_nothing(hass: HomeAssistant) -> None:
    games = SimpleNamespace(data=dict(LISTED), last_update_success=False)
    registry, update = await _setup(hass, games)
    for _ in range(image.GONE_AFTER + 2):
        update()
    games.last_update_success, games.data = True, {}
    for _ in range(image.GONE_AFTER + 2):
        update()
    assert _games(registry) == {"ppsa38500", "cusa00556", "art"}
