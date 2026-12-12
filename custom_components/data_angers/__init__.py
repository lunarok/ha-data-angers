"""The Data Angers integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import Address, DataAngersClient
from .const import CONF_ADDRESS, CONF_MODULES

PLATFORMS: list[Platform] = []


@dataclass
class DataAngersData:
    """Runtime data of a Data Angers config entry."""

    client: DataAngersClient
    address: Address
    modules: list[str]


type DataAngersConfigEntry = ConfigEntry[DataAngersData]


async def async_setup_entry(hass: HomeAssistant, entry: DataAngersConfigEntry) -> bool:
    """Set up Data Angers from a config entry."""
    entry.runtime_data = DataAngersData(
        client=DataAngersClient(async_get_clientsession(hass)),
        address=Address.from_dict(entry.data[CONF_ADDRESS]),
        modules=list(entry.options.get(CONF_MODULES, [])),
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DataAngersConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(
    hass: HomeAssistant, entry: DataAngersConfigEntry
) -> None:
    """Reload the entry when its options (modules) change."""
    await hass.config_entries.async_reload(entry.entry_id)
