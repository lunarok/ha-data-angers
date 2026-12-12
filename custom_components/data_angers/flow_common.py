"""Pieces shared by the config flow and the device flow."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import AtmoDataAuthError, AtmoDataClient, DataAngersError

_LOGGER = logging.getLogger(__name__)

# Where to request an Atmo Data account.
ATMO_DATA_SIGNUP = {"url": "https://admindata.atmo-france.org/inscription-api"}

ATMO_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): TextSelector(
            TextSelectorConfig(type=TextSelectorType.TEXT, autocomplete="username")
        ),
        vol.Required(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.PASSWORD, autocomplete="current-password"
            )
        ),
    }
)


async def async_check_atmo_data(hass: Any, user_input: dict[str, Any]) -> str | None:
    """Log in to Atmo Data; return an error key, or None if the account works."""
    client = AtmoDataClient(
        async_get_clientsession(hass),
        user_input[CONF_USERNAME].strip(),
        user_input[CONF_PASSWORD],
    )
    try:
        await client.async_login()
    except AtmoDataAuthError:
        return "invalid_auth"
    except DataAngersError:
        _LOGGER.exception("Error while logging in to Atmo Data")
        return "atmo_cannot_connect"
    return None
