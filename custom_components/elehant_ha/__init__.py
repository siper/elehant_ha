"""Elehant HA integration for Bluetooth advertisement monitoring."""

import logging
from typing import Final

from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN

_LOGGER: Final = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up Elehant HA integration."""
    _LOGGER.debug("Setting up Elehant HA integration")

    # Initialize domain data
    hass.data.setdefault(DOMAIN, {})

    _LOGGER.debug("Elehant HA integration setup completed")
    return True


async def async_setup_entry(hass: HomeAssistant, entry) -> bool:
    """Set up Elehant HA from config entry."""
    _LOGGER.debug("Setting up Elehant HA entry")

    # Forward sensor platform setup
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])

    return True


async def async_unload_entry(hass: HomeAssistant, entry) -> bool:
    """Unload Elehant HA entry."""
    _LOGGER.debug("Unloading Elehant HA entry")

    # Unload sensor platform
    await hass.config_entries.async_forward_entry_unload(entry, "sensor")

    # Clear domain data
    hass.data.pop(DOMAIN, None)

    return True