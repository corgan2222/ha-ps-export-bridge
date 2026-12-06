"""Fixtures for the config flow tests (pytest-homeassistant-custom-component)."""

from collections.abc import Generator
from unittest.mock import patch

import pytest

from homeassistant.core import HomeAssistant


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Lets Home Assistant load custom_components/ha_ps5."""


@pytest.fixture(autouse=True)
def skip_dependencies(hass: HomeAssistant) -> None:
    """The manifest's dependencies (frontend, http, ...) count as loaded: the flows do not need them, and the
    frontend would need its package installed."""
    hass.config.components.update({"ffmpeg", "frontend", "http", "media_source"})


@pytest.fixture(autouse=True)
def no_setup() -> Generator[None]:
    """A created or reloaded entry is not set up for real: setup asks the console over the network."""
    with (
        patch("custom_components.ha_ps5.async_setup", return_value=True),
        patch("custom_components.ha_ps5.async_setup_entry", return_value=True),
        patch("custom_components.ha_ps5.async_unload_entry", return_value=True),
    ):
        yield
