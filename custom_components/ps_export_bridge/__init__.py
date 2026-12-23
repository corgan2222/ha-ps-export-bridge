"""PS Export Bridge: the console's screenshots and videos in Home Assistant's media browser, and optionally all its
values straight from the payload instead of MQTT.

It also relays the payload's requests to Sony when the console cannot reach the PlayStation Network itself
(views.RelayView), and brings the payload's dashboard cards along (frontend/ps-export-bridge-card.js).

Over MQTT the console's live values, games and trophies come from the payload's MQTT discovery; this integration joins
that device and adds the captures. With "direct" on, it asks the payload's web API itself and makes the same entities
MQTT would. The captures are passed through from the console while they are looked at, never copied.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import aiohttp
import voluptuous as vol
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.update_coordinator import UpdateFailed

from .account import AccountCoordinator, borrowed_npsso, hand_to_console
from .cloud import Cloud, start_title
from .console import Console
from .const import CONF_CONSOLE_ID, CONF_DIRECT, CONF_NPSSO, CONF_PREFIX, CONF_TOKEN, DOMAIN, WEB_PORT
from .coordinator import (
    TOKENS,
    CapturesCoordinator,
    EventsCoordinator,
    ExtrasCoordinator,
    GamesCoordinator,
    Ps5Coordinator,
    get_json,
    headers,
)
from .game import DATA_GAME, Game, GameView, adopt, forget_unused, has_old, is_game, ps5_entries
from .names import choose_prefixes
from .views import MediaProxyView, RelayView

_LOGGER = logging.getLogger(__name__)
CARDS = Path(__file__).parent / "frontend" / "ps-export-bridge-card.js"
CARDS_URL = "/ps_export_bridge/ps-export-bridge-card.js"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.IMAGE,
    Platform.BUTTON,
    Platform.NOTIFY,
    Platform.SELECT,
    Platform.EVENT,
    Platform.MEDIA_PLAYER,
]
GAME_PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.IMAGE]


@dataclass
class Ps5Data:
    """What one console's entry keeps."""

    console: Console
    coordinator: Ps5Coordinator | None  # the direct way's live values
    extras: ExtrasCoordinator | None  # the direct way's trophies, history, games to choose
    games: GamesCoordinator | None  # the direct way's games with their attributes
    account: AccountCoordinator | None  # with the direct way or an NPSSO of its own
    captures: CapturesCoordinator
    events: EventsCoordinator | None  # the direct way's download and storage events
    cloud: Cloud  # waking and starting through Sony's cloud


type Ps5ConfigEntry = ConfigEntry[Ps5Data]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """What serves every console: the action, the media and relay views (each finds its console by the entry in
    its path) and the dashboard cards."""
    _register_actions(hass)
    hass.http.register_view(MediaProxyView(hass))
    hass.http.register_view(RelayView(hass))
    from .sensor import MACHINE_KEYS, PROGRESS  # here, since the platforms import this module

    hass.data[DATA_GAME] = game = Game(hass)
    await game.load()
    hass.http.register_view(GameView(hass, frozenset(PROGRESS), MACHINE_KEYS))
    await _serve_cards(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: Ps5ConfigEntry) -> bool:
    """Set up one console, or the game."""
    if is_game(entry):
        adopt(hass, entry)
        forget_unused(hass, entry)
        await hass.config_entries.async_forward_entry_setups(entry, GAME_PLATFORMS)
        entry.async_on_unload(hass.data[DATA_GAME].close)
        return True
    _keep_prefix(hass, entry)
    prefix = entry.data[CONF_PREFIX]
    host = entry.data[CONF_HOST]
    console = Console(hass, host, entry.data[CONF_PORT], entry.data[CONF_TOKEN])
    TOKENS[host] = entry.data[CONF_TOKEN]
    direct = bool(entry.options.get(CONF_DIRECT, entry.data.get(CONF_DIRECT, False)))
    # The console's ID names its MQTT device (identifier ps5_<id>); learned once, while the console answers.
    if not entry.data.get(CONF_CONSOLE_ID):
        try:
            state = await get_json(hass, host, "/api/state", 8)
            if console_id := (state.get("console") or {}).get("id"):
                hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_CONSOLE_ID: console_id})
        except UpdateFailed:
            pass
    coordinator = extras = games = events = None
    captures = CapturesCoordinator(hass, entry, console)
    asked = [captures]
    if direct:
        coordinator = Ps5Coordinator(hass, entry, host)
        extras = ExtrasCoordinator(hass, entry, host, prefix)
        games = GamesCoordinator(hass, entry, host, prefix)
        events = EventsCoordinator(hass, entry, host, prefix)
        asked += [coordinator, extras, games, events]
    # A console that is off still sets up: its entities start unavailable, as over MQTT, and the media player can
    # wake it. Asked side by side, so a console that is off costs one timeout, not the sum of all. A refused token
    # is no reason to wait: setup stops and Home Assistant asks for a new pairing.
    await asyncio.gather(*(c.async_refresh() for c in asked))
    for c in asked:
        if isinstance(c.last_exception, ConfigEntryAuthFailed):
            raise c.last_exception
    # The account: over MQTT the payload sends it itself; this integration makes it with the direct way, or when it has
    # an NPSSO of its own because neither the payload nor the PlayStation Network integration has the account.
    npsso = entry.options.get(CONF_NPSSO) or None
    account = None
    if direct or npsso:
        account = AccountCoordinator(hass, entry, host, npsso)
        await account.async_refresh()
    elif borrowed := borrowed_npsso(hass):
        # Over MQTT the payload sends the account itself, once it has one: hand it the PlayStation Network
        # integration's.
        # ponytail: looked at once at setup; a PSN integration that loads later is picked up at the next reload.
        entry.async_create_background_task(
            hass, hand_to_console(hass, host, borrowed), f"{DOMAIN} hand over the account"
        )
    entry.runtime_data = Ps5Data(console, coordinator, extras, games, account, captures, events, Cloud(hass, entry))
    # Tell the payload where the relay is, now and every two minutes: the payload forgets it when it starts again, and
    # its web
    # page shows Home Assistant as connected while it knows the relay.
    await _offer_relay(hass, entry)

    async def offer_again(_now) -> None:
        # A coroutine function: Home Assistant runs it in its loop. A plain lambda would run in a worker thread,
        # where creating the task fails without a word.
        await _offer_relay(hass, entry)

    entry.async_on_unload(async_track_time_interval(hass, offer_again, timedelta(minutes=2)))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if coordinator is not None:
        # The game's values go to its own device (game.py).
        @callback
        def pass_on() -> None:
            hass.data[DATA_GAME].hear_ps5(prefix, coordinator.data if coordinator.last_update_success else None)

        entry.async_on_unload(coordinator.async_add_listener(pass_on))
        entry.async_on_unload(lambda: hass.data[DATA_GAME].hear_ps5(prefix, None))
        pass_on()
        if has_old(hass, entry):
            hass.data[DATA_GAME].make_entry()  # its sensors move, also while the PS5 is off
    return True


def _keep_prefix(hass: HomeAssistant, entry: Ps5ConfigEntry) -> None:
    """Gives the entry the start of its entity IDs once: ps_export_bridge for the first console, ps_export_bridge_<end
    of its ID> for
    each further one. Chosen without waiting on anything, so two consoles setting up at once cannot both take it."""
    if entry.data.get(CONF_PREFIX):
        return
    entries = sorted(
        ps5_entries(hass),
        key=lambda e: (getattr(e, "created_at", None) is None, getattr(e, "created_at", None) or 0, e.entry_id),
    )
    chosen = choose_prefixes(
        [(e.entry_id, e.data.get(CONF_PREFIX), e.data.get(CONF_CONSOLE_ID) or "") for e in entries]
    )
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_PREFIX: chosen[entry.entry_id]})


async def async_unload_entry(hass: HomeAssistant, entry: Ps5ConfigEntry) -> bool:
    """Unload one console; the payload forgets the relay, which no longer answers for it."""
    if is_game(entry):
        return await hass.config_entries.async_unload_platforms(entry, GAME_PLATFORMS)
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await _offer_relay(hass, entry, withdraw=True)
    return True


async def _offer_relay(hass: HomeAssistant, entry: Ps5ConfigEntry, withdraw: bool = False) -> None:
    """PUT /api/psn/relay on the payload with this Home Assistant's own address; the payload uses it only when it cannot
    reach Sony itself. withdraw sends an empty address, which the payload takes as no relay."""
    try:
        base = get_url(hass, allow_external=False, allow_cloud=False, prefer_external=False)
    except NoURLAvailableError:
        return
    url = "" if withdraw else f"{base}/api/ps_export_bridge/relay/{entry.entry_id}"
    host = entry.data[CONF_HOST]
    try:
        async with async_get_clientsession(hass).put(
            f"http://{host}:{WEB_PORT}/api/psn/relay",
            json={"url": url},
            headers=headers(host),
            timeout=aiohttp.ClientTimeout(total=8),
        ) as answer:
            if answer.status != 200:
                _LOGGER.debug("The payload at %s did not take the relay: %s", host, answer.status)
    except (aiohttp.ClientError, TimeoutError):
        pass  # the console is off; the next try comes in two minutes


async def _serve_cards(hass: HomeAssistant) -> None:
    """The payload's dashboard cards, loaded on every page: no resource to add by hand. A copy added by hand as well
    does
    no harm, the cards define their elements only once."""
    if not CARDS.is_file():
        return
    await hass.http.async_register_static_paths([StaticPathConfig(CARDS_URL, str(CARDS), True)])
    version = (await hass.async_add_executor_job(CARDS.stat)).st_mtime_ns
    add_extra_js_url(hass, f"{CARDS_URL}?v={version}")


def _register_actions(hass: HomeAssistant) -> None:
    """ps_export_bridge.start_game: a game or app by name or title ID, on one console or the only one."""

    async def start_game(call: ServiceCall) -> ServiceResponse:
        entries = [e for e in hass.config_entries.async_loaded_entries(DOMAIN) if not is_game(e)]
        wanted = call.data.get("console")
        if wanted:
            entries = [e for e in entries if wanted in (e.entry_id, e.data.get(CONF_HOST), e.title)]
        if len(entries) != 1:
            raise ServiceValidationError("Name the PS5 (its address) when PS Export Bridge has none or several.")
        title_id = await start_title(hass, entries[0], call.data["title"])
        return {"title_id": title_id}

    hass.services.async_register(
        DOMAIN,
        "start_game",
        start_game,
        schema=vol.Schema({vol.Required("title"): cv.string, vol.Optional("console"): cv.string}),
        supports_response=SupportsResponse.OPTIONAL,
    )
