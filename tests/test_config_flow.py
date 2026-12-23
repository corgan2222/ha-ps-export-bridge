"""The config flow (user, zeroconf, code, reauth) and the options flow of PS Export Bridge. Nothing reaches the network:
pair, the PlayStation Network client and the Remote Play registration are patched."""

from ipaddress import ip_address
from unittest.mock import AsyncMock, patch

import aiohttp
import pytest
from homeassistant.config_entries import SOURCE_USER, SOURCE_ZEROCONF
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ps_export_bridge.config_flow import CONF_CODE, CONF_PIN, PairError, pair
from custom_components.ps_export_bridge.const import (
    CONF_CONSOLE_ID,
    CONF_CREDENTIAL,
    CONF_DIRECT,
    CONF_NPSSO,
    CONF_TOKEN,
    DEFAULT_PORT,
    DOMAIN,
    WEB_PORT,
)
from custom_components.ps_export_bridge.psn import PsnError
from custom_components.ps_export_bridge.remoteplay import RegisterError

HOST = "192.0.2.10"
NEW_HOST = "192.0.2.20"
CONSOLE_ID = "0a1b2c3d4e5f"
TOKEN = "token-1"
PAIRED = {"token": TOKEN, "port": 9170, "console_id": CONSOLE_ID}
NPSSO = "a" * 64
OTHER_NPSSO = "b" * 64
# A RegistKey whose ASCII spells the hex number 0x12345678.
REGIST_KEY = "3132333435363738"
CREDENTIAL = str(0x12345678)

PAIR = "custom_components.ps_export_bridge.config_flow.pair"


def _entry(hass: HomeAssistant, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CONSOLE_ID,
        title=f"PS5 {HOST}",
        version=2,
        options=options,
        data={
            CONF_HOST: HOST,
            CONF_PORT: DEFAULT_PORT,
            CONF_TOKEN: "old",
            CONF_CONSOLE_ID: CONSOLE_ID,
            CONF_DIRECT: True,
        },
    )
    entry.add_to_hass(hass)
    return entry


def _zeroconf(host: str = HOST, properties: dict | None = None) -> ZeroconfServiceInfo:
    return ZeroconfServiceInfo(
        ip_address=ip_address(host),
        ip_addresses=[ip_address(host)],
        hostname="ps5.local.",
        name="PS5._ps-bridge._tcp.local.",
        port=WEB_PORT,
        type="_ps-bridge._tcp.local.",
        properties={"id": CONSOLE_ID, "model": "PS5 Pro"} if properties is None else properties,
    )


async def _ps5_form(hass: HomeAssistant) -> dict:
    """The form for a PS5, by way of the menu."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["ps5", "pc"]
    return await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "ps5"})


# The user step.


async def test_a_pc_needs_nothing_and_comes_once(hass: HomeAssistant) -> None:
    """GTA VI on a PC: one choice makes the entry, and the menu is not shown again."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"next_step_id": "pc"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert (result["title"], result["data"], result["options"]) == ("GTA VI", {"kind": "game"}, {"shared": True})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert (result["type"], result["step_id"]) == (FlowResultType.FORM, "ps5")


async def test_the_game_has_options_of_its_own(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=2, unique_id="gta6", data={"kind": "game"}, options={"shared": True})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "game"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"shared": False})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"shared": False}


async def test_user_success(hass: HomeAssistant) -> None:
    result = await _ps5_form(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "ps5"
    assert result["errors"] == {}

    with patch(PAIR, return_value=PAIRED) as paired:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: f" {HOST} ", CONF_CODE: "123456"}
        )
    paired.assert_awaited_once_with(hass, HOST, "123456")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"PS5 {HOST}"
    assert result["data"] == {
        CONF_HOST: HOST,
        CONF_PORT: 9170,
        CONF_TOKEN: TOKEN,
        CONF_CONSOLE_ID: CONSOLE_ID,
        CONF_DIRECT: True,
    }
    assert result["result"].unique_id == CONSOLE_ID


async def test_user_default_port_and_host_as_id(hass: HomeAssistant) -> None:
    """An answer without port and console ID: the default port, and the address keeps the entry unique."""
    result = await _ps5_form(hass)
    with patch(PAIR, return_value={"token": TOKEN}):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: HOST, CONF_CODE: "123456"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PORT] == DEFAULT_PORT
    assert result["data"][CONF_CONSOLE_ID] == HOST
    assert result["result"].unique_id == HOST


@pytest.mark.parametrize(
    ("reason", "field"), [("cannot_connect", "base"), ("invalid_code", CONF_CODE), ("too_old", CONF_CODE)]
)
async def test_user_error_then_success(hass: HomeAssistant, reason: str, field: str) -> None:
    result = await _ps5_form(hass)
    with patch(PAIR, side_effect=PairError(reason)):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: HOST, CONF_CODE: "000000"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "ps5"
    assert result["errors"] == {field: reason}

    with patch(PAIR, return_value=PAIRED):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: HOST, CONF_CODE: "123456"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == CONSOLE_ID
    assert result["data"][CONF_TOKEN] == TOKEN


async def test_user_already_configured_updates_entry(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await _ps5_form(hass)
    with patch(PAIR, return_value={"token": "new", "port": 9171, "console_id": CONSOLE_ID}):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: NEW_HOST, CONF_CODE: "123456"}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == NEW_HOST
    assert entry.data[CONF_PORT] == 9171
    assert entry.data[CONF_TOKEN] == "new"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


# Zeroconf and the code step.


async def test_zeroconf_success(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf())
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "code"
    assert result["description_placeholders"] == {"host": HOST, "model": "PS5 Pro"}
    flow = next(f for f in hass.config_entries.flow.async_progress() if f["flow_id"] == result["flow_id"])
    assert flow["context"]["title_placeholders"] == {"name": f"PS5 Pro ({HOST})"}
    assert flow["context"]["unique_id"] == CONSOLE_ID

    with patch(PAIR, return_value=PAIRED) as paired:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "123456"})
    paired.assert_awaited_once_with(hass, HOST, "123456")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == f"PS5 {HOST}"
    assert result["data"] == {
        CONF_HOST: HOST,
        CONF_PORT: 9170,
        CONF_TOKEN: TOKEN,
        CONF_CONSOLE_ID: CONSOLE_ID,
        CONF_DIRECT: True,
    }
    assert result["result"].unique_id == CONSOLE_ID


async def test_zeroconf_model_defaults_to_ps5(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf(properties={"id": CONSOLE_ID})
    )
    assert result["description_placeholders"] == {"host": HOST, "model": "PS5"}


async def test_zeroconf_not_ps_export_bridge(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf(properties={"model": "PS5"})
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_ps_export_bridge"


async def test_zeroconf_already_configured_updates_host(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf(NEW_HOST)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == NEW_HOST
    assert entry.data[CONF_TOKEN] == "old"


@pytest.mark.parametrize(
    ("reason", "field"), [("cannot_connect", "base"), ("invalid_code", CONF_CODE), ("too_old", CONF_CODE)]
)
async def test_zeroconf_code_error_then_success(hass: HomeAssistant, reason: str, field: str) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_ZEROCONF}, data=_zeroconf())
    with patch(PAIR, side_effect=PairError(reason)):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "000000"})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "code"
    assert result["errors"] == {field: reason}

    with patch(PAIR, return_value=PAIRED):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "123456"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == CONSOLE_ID
    assert result["data"][CONF_HOST] == HOST


# Reauth.


async def test_reauth_success(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["description_placeholders"]["host"] == HOST

    with patch(PAIR, return_value={"token": "new", "port": 9171, "console_id": CONSOLE_ID}) as paired:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "123456"})
    paired.assert_awaited_once_with(hass, HOST, "123456")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_TOKEN] == "new"
    assert entry.data[CONF_PORT] == 9171
    assert entry.data[CONF_HOST] == HOST


@pytest.mark.parametrize(
    ("reason", "field"), [("cannot_connect", "base"), ("invalid_code", CONF_CODE), ("too_old", CONF_CODE)]
)
async def test_reauth_error_then_success(hass: HomeAssistant, reason: str, field: str) -> None:
    entry = _entry(hass)
    result = await entry.start_reauth_flow(hass)
    with patch(PAIR, side_effect=PairError(reason)):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "000000"})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["errors"] == {field: reason}

    with patch(PAIR, return_value={"token": "new", "console_id": CONSOLE_ID}):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "123456"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_TOKEN] == "new"
    assert entry.data[CONF_PORT] == DEFAULT_PORT


async def test_reauth_wrong_console(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await entry.start_reauth_flow(hass)
    with patch(PAIR, return_value={"token": "new", "port": 9171, "console_id": "ffffffffffff"}):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_CODE: "123456"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_console"
    assert entry.data[CONF_TOKEN] == "old"


# pair itself, against a mocked payload.

PAIR_URL = f"http://{HOST}:{WEB_PORT}/api/pair"


async def test_pair_answer(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.post(PAIR_URL, json=PAIRED)
    assert await pair(hass, HOST, " 123456 ") == PAIRED
    assert aioclient_mock.mock_calls[0][2] == {"code": "123456"}


@pytest.mark.parametrize(
    ("answer", "reason"),
    [
        ({"status": 404, "json": {"error": "not found"}}, "too_old"),
        ({"status": 403, "json": {"error": "wrong code"}}, "invalid_code"),
        ({"status": 200, "json": {}}, "invalid_code"),
        ({"exc": aiohttp.ClientError()}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
    ],
)
async def test_pair_refused(hass: HomeAssistant, aioclient_mock, answer: dict, reason: str) -> None:
    aioclient_mock.post(PAIR_URL, **answer)
    with pytest.raises(PairError) as err:
        await pair(hass, HOST, "123456")
    assert err.value.reason == reason


# The options flow.

SIGN_IN = "custom_components.ps_export_bridge.config_flow.PsnClient.sign_in"
PSN_GET = "custom_components.ps_export_bridge.config_flow.PsnClient.get"
REGISTER = "custom_components.ps_export_bridge.config_flow.register"
BORROWED = "custom_components.ps_export_bridge.config_flow.borrowed_npsso"


def _options(**changes) -> dict:
    return {CONF_DIRECT: True, CONF_NPSSO: "", CONF_PIN: "", CONF_CREDENTIAL: ""} | changes


async def test_options_save_unchanged(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    with patch(SIGN_IN) as sign_in:
        result = await hass.config_entries.options.async_configure(result["flow_id"], _options())
    sign_in.assert_not_called()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_DIRECT: True, CONF_NPSSO: "", CONF_CREDENTIAL: ""}


async def test_options_stored_npsso_not_signed_in_again(hass: HomeAssistant) -> None:
    entry = _entry(hass, **{CONF_NPSSO: NPSSO})
    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(SIGN_IN) as sign_in:
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_NPSSO: NPSSO, CONF_DIRECT: False})
        )
    sign_in.assert_not_called()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_DIRECT: False, CONF_NPSSO: NPSSO, CONF_CREDENTIAL: ""}


async def test_options_npsso_format_then_success(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], _options(**{CONF_NPSSO: "short"}))
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_NPSSO: "npsso_format"}

    with patch(SIGN_IN) as sign_in:
        result = await hass.config_entries.options.async_configure(result["flow_id"], _options(**{CONF_NPSSO: NPSSO}))
    sign_in.assert_awaited_once()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_NPSSO] == NPSSO


async def test_options_npsso_refused_then_success(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(SIGN_IN, side_effect=PsnError("no code")):
        result = await hass.config_entries.options.async_configure(result["flow_id"], _options(**{CONF_NPSSO: NPSSO}))
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_NPSSO: "npsso_refused"}
    assert result["description_placeholders"]["error"] == "no code"

    with patch(SIGN_IN):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_NPSSO: OTHER_NPSSO})
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_NPSSO] == OTHER_NPSSO


async def test_options_credential_format_then_success(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], _options(**{CONF_CREDENTIAL: "zz"}))
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_CREDENTIAL: "credential_format"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], _options(**{CONF_CREDENTIAL: " 123456789 "})
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CREDENTIAL] == "123456789"


async def test_options_pin_pairs_and_stores_credential(hass: HomeAssistant) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    with (
        patch(SIGN_IN),
        patch(PSN_GET, return_value={"accountId": "1234567890123456789"}) as get,
        patch(REGISTER, return_value={"PS5-RegistKey": REGIST_KEY, "PS5-Nickname": "PS5"}) as register,
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_NPSSO: NPSSO, CONF_PIN: "1234 5678"})
        )
    get.assert_awaited_once_with("/trophy/v1/users/me/trophySummary")
    register.assert_awaited_once_with(HOST, "1234567890123456789", "12345678")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_DIRECT: True, CONF_NPSSO: NPSSO, CONF_CREDENTIAL: CREDENTIAL}


async def test_options_pin_with_borrowed_npsso(hass: HomeAssistant) -> None:
    """No NPSSO typed: pairing takes the PlayStation Network integration's."""
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    with (
        patch(BORROWED, return_value=NPSSO),
        patch(PSN_GET, return_value={"accountId": "42"}),
        patch(REGISTER, return_value={"PS5-RegistKey": REGIST_KEY}),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_PIN: "12345678"})
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CREDENTIAL] == CREDENTIAL
    assert entry.options[CONF_NPSSO] == ""


@pytest.mark.parametrize(
    "patches",
    [
        {REGISTER: {"side_effect": RegisterError("the console refused the PIN")}},
        {REGISTER: {"return_value": {"PS5-Nickname": "PS5"}}},  # an answer without a RegistKey
        {PSN_GET: {"return_value": {}}},  # Sony names no account
        {PSN_GET: {"side_effect": PsnError("HTTP 401")}},
    ],
    ids=["register_refused", "no_regist_key", "no_account_id", "psn_refused"],
)
async def test_options_pin_failed_then_success(hass: HomeAssistant, patches: dict) -> None:
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    failing = {
        PSN_GET: {"return_value": {"accountId": "42"}},
        REGISTER: {"return_value": {"PS5-RegistKey": REGIST_KEY}},
    }
    failing |= patches
    with patch(SIGN_IN), patch(PSN_GET, **failing[PSN_GET]), patch(REGISTER, **failing[REGISTER]):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_NPSSO: NPSSO, CONF_PIN: "12345678"})
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_PIN: "pin_failed"}
    assert result["description_placeholders"]["error"]

    with (
        patch(SIGN_IN),
        patch(PSN_GET, return_value={"accountId": "42"}),
        patch(REGISTER, return_value={"PS5-RegistKey": REGIST_KEY}),
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_NPSSO: NPSSO, CONF_PIN: "12345678"})
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CREDENTIAL] == CREDENTIAL


async def test_options_pin_without_account(hass: HomeAssistant) -> None:
    """A PIN with neither an NPSSO nor the PlayStation Network integration cannot pair."""
    entry = _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(BORROWED, return_value=None), patch(REGISTER) as register:
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_PIN: "12345678"})
        )
    register.assert_not_called()
    assert result["errors"] == {CONF_PIN: "pin_failed"}


async def test_options_borrowed_npsso_not_stored(hass: HomeAssistant) -> None:
    """The field shows the PlayStation Network integration's NPSSO; saved unchanged, no copy is kept."""
    entry = _entry(hass)
    with patch(BORROWED, return_value=NPSSO):
        result = await hass.config_entries.options.async_init(entry.entry_id)
        schema = result["data_schema"].schema
        assert next(k for k in schema if k == CONF_NPSSO).default() == NPSSO
        with patch(SIGN_IN, new=AsyncMock()):
            result = await hass.config_entries.options.async_configure(
                result["flow_id"], _options(**{CONF_NPSSO: NPSSO})
            )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_NPSSO] == ""
