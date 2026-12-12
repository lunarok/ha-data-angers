"""Actions of Data Angers: where to dispose of a waste ("Où jeter ?")."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DataAngersClient, DataAngersError
from .const import DOMAIN, SERVICE_WHERE_TO_DISPOSE
from .dropoff import async_sorting_guide, nearest_for, search

ATTR_QUERY = "query"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_LIMIT = "limit"

WHERE_TO_DISPOSE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_QUERY): vol.All(cv.string, vol.Length(min=2)),
        vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Optional(ATTR_LIMIT, default=5): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=20)
        ),
    }
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""

    async def where_to_dispose(call: ServiceCall) -> ServiceResponse:
        points = None
        centre = None
        if entry_id := call.data.get(ATTR_CONFIG_ENTRY_ID):
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry is None or entry.domain != DOMAIN:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="unknown_place",
                    translation_placeholders={"entry": entry_id},
                )
            if entry.state is ConfigEntryState.LOADED:
                data = entry.runtime_data
                if data.dropoff:
                    points = data.dropoff.data
                if data.recycling and data.recycling.data:
                    centre = data.recycling.data.centre.name
        client = DataAngersClient(async_get_clientsession(hass))
        try:
            items = await async_sorting_guide(hass, client)
        except DataAngersError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="sorting_guide_error"
            ) from err
        found: list[dict[str, Any]] = []
        for item in search(items, call.data[ATTR_QUERY], call.data[ATTR_LIMIT]):
            answer = item.as_dict()
            answer["nearest"] = nearest_for(points, item)
            if "recycling_centre" in item.destinations:
                answer["recycling_centre"] = centre
            found.append(answer)
        return {"query": call.data[ATTR_QUERY], "items": found}

    hass.services.async_register(
        DOMAIN,
        SERVICE_WHERE_TO_DISPOSE,
        where_to_dispose,
        schema=WHERE_TO_DISPOSE_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
