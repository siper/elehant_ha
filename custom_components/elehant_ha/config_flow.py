"""Config flow for Elehant HA integration."""

import logging
from typing import Any, Dict, Optional

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class ElehantConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Elehant HA."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._name: Optional[str] = None

    async def async_step_user(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is not None:
            self._name = user_input.get(CONF_NAME, "Elehant Meters")
            return self._create_entry()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Optional(
                    CONF_NAME,
                    default="Elehant Meters"
                ): str,
            })
        )

    async def async_step_import(
        self, import_info: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle import from configuration.yaml or auto-setup."""
        self._name = "Elehant Meters"
        return self._create_entry()

    def _create_entry(self) -> FlowResult:
        """Create the config entry."""
        return self.async_create_entry(
            title=self._name or "Elehant Meters",
            data={},
        )