"""The Data Angers integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import Address, DataAngersClient
from .const import (
    CONF_ADDRESS,
    CONF_MODULES,
    CONF_RECYCLING_CENTRE,
    MODULE_WASTE,
    NEAREST_CENTRE,
)
from .coordinator import CollectionCoordinator, RecyclingCoordinator

WASTE_PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.SENSOR,
]


@dataclass
class DataAngersData:
    """Runtime data of a Data Angers config entry."""

    client: DataAngersClient
    address: Address
    modules: list[str]
    collections: CollectionCoordinator | None = None
    recycling: RecyclingCoordinator | None = None


type DataAngersConfigEntry = ConfigEntry[DataAngersData]


def _platforms(entry: DataAngersConfigEntry) -> list[Platform]:
    return WASTE_PLATFORMS if MODULE_WASTE in entry.runtime_data.modules else []


async def async_setup_entry(hass: HomeAssistant, entry: DataAngersConfigEntry) -> bool:
    """Set up Data Angers from a config entry."""
    client = DataAngersClient(async_get_clientsession(hass))
    address = Address.from_dict(entry.data[CONF_ADDRESS])
    data = DataAngersData(
        client=client,
        address=address,
        modules=list(entry.options.get(CONF_MODULES, [])),
    )
    if MODULE_WASTE in data.modules:
        data.collections = CollectionCoordinator(hass, entry, client, address)
        data.recycling = RecyclingCoordinator(
            hass,
            entry,
            client,
            address,
            entry.options.get(CONF_RECYCLING_CENTRE, NEAREST_CENTRE),
        )
        await data.collections.async_config_entry_first_refresh()
        await data.recycling.async_config_entry_first_refresh()
    entry.runtime_data = data
    if data.collections and data.recycling:
        data.collections.async_start_midnight_refresh()
        data.recycling.async_start_clock()
    await hass.config_entries.async_forward_entry_setups(entry, _platforms(entry))
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DataAngersConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, _platforms(entry))


async def _async_update_listener(
    hass: HomeAssistant, entry: DataAngersConfigEntry
) -> None:
    """Reload the entry when its options (modules) change."""
    await hass.config_entries.async_reload(entry.entry_id)
