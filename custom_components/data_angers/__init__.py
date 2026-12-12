"""The Data Angers integration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .api import Address, AtmoDataClient, DataAngersClient
from .const import (
    ATMO_DATA_MODULES,
    CONF_ADDRESS,
    CONF_POLLEN_SPECIES,
    CONF_RECYCLING_CENTRE,
    DOMAIN,
    KIND_POLLEN,
    KIND_WASTE,
    MODULE_AIR,
    MODULE_DROPOFF,
    MODULE_EPISODES,
    MODULE_PARKING,
    MODULE_POLLEN,
    MODULE_TRANSPORT,
    MODULE_WASTE,
    MODULE_WORKS,
    NEAREST_CENTRE,
)
from .coordinator import (
    AirQualityCoordinator,
    CollectionCoordinator,
    EpisodeCoordinator,
    PollenCoordinator,
    PollenIndexCoordinator,
    RecyclingCoordinator,
)
from .devices import (
    async_migrate_to_devices,
    entry_modules,
    subentry_settings,
)
from .dropoff import DropoffCoordinator
from .intents import async_setup_intents
from .migration import async_rename_entities
from .parking import ParkingCoordinator
from .services import async_setup_services
from .transport import TransportCoordinator
from .works import WorksCoordinator

MODULE_PLATFORMS: dict[str, list[Platform]] = {
    MODULE_WASTE: [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR],
    MODULE_AIR: [Platform.SENSOR],
    MODULE_POLLEN: [Platform.BINARY_SENSOR, Platform.SENSOR],
    MODULE_EPISODES: [Platform.BINARY_SENSOR],
    MODULE_TRANSPORT: [Platform.BINARY_SENSOR, Platform.SENSOR],
    MODULE_PARKING: [Platform.BINARY_SENSOR, Platform.SENSOR],
    MODULE_WORKS: [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR],
    MODULE_DROPOFF: [Platform.SENSOR],
}


@dataclass
class DataAngersData:
    """Runtime data of a Data Angers config entry."""

    client: DataAngersClient
    address: Address
    modules: list[str]
    # Subentry (device) of each module.
    subentry_of: dict[str, str]
    collections: CollectionCoordinator | None = None
    recycling: RecyclingCoordinator | None = None
    air: AirQualityCoordinator | None = None
    pollen: PollenCoordinator | None = None
    pollen_index: PollenIndexCoordinator | None = None
    episodes: EpisodeCoordinator | None = None
    transport: TransportCoordinator | None = None
    parking: ParkingCoordinator | None = None
    works: WorksCoordinator | None = None
    dropoff: DropoffCoordinator | None = None


type DataAngersConfigEntry = ConfigEntry[DataAngersData]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Lovelace cards shipped with the integration, served from frontend/.
CARDS_URL = f"/{DOMAIN}/frontend"
CARDS = ["data-angers-cards.js"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the Lovelace cards and load them in every dashboard."""
    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                CARDS_URL, str(Path(__file__).parent / "frontend"), cache_headers=False
            )
        ]
    )
    if "frontend" in hass.config.components:
        for card in CARDS:
            # The version makes browsers load the card again after an update.
            add_extra_js_url(hass, f"{CARDS_URL}/{card}?v={integration.version}")
    async_setup_services(hass)
    async_setup_intents(hass)
    return True


def _platforms(entry: DataAngersConfigEntry) -> list[Platform]:
    platforms = {
        platform
        for module in entry.runtime_data.modules
        for platform in MODULE_PLATFORMS.get(module, [])
    }
    return sorted(platforms)


async def async_setup_entry(hass: HomeAssistant, entry: DataAngersConfigEntry) -> bool:
    """Set up Data Angers from a config entry."""
    client = DataAngersClient(async_get_clientsession(hass))
    address = Address.from_dict(entry.data[CONF_ADDRESS])
    modules, subentry_of = entry_modules(entry)
    data = DataAngersData(
        client=client, address=address, modules=modules, subentry_of=subentry_of
    )
    if MODULE_WASTE in data.modules:
        data.collections = CollectionCoordinator(hass, entry, client, address)
        data.recycling = RecyclingCoordinator(
            hass,
            entry,
            client,
            address,
            subentry_settings(entry, KIND_WASTE).get(
                CONF_RECYCLING_CENTRE, NEAREST_CENTRE
            ),
        )
        await data.collections.async_config_entry_first_refresh()
        await data.recycling.async_config_entry_first_refresh()
    if MODULE_AIR in data.modules:
        data.air = AirQualityCoordinator(hass, entry, client, address)
        await data.air.async_config_entry_first_refresh()
    atmo: AtmoDataClient | None = None
    if any(module in ATMO_DATA_MODULES for module in data.modules):
        if not entry.data.get(CONF_USERNAME) or not entry.data.get(CONF_PASSWORD):
            raise ConfigEntryAuthFailed("An Atmo Data account is needed")
        atmo = AtmoDataClient(
            async_get_clientsession(hass),
            entry.data[CONF_USERNAME],
            entry.data[CONF_PASSWORD],
        )
    if MODULE_EPISODES in data.modules:
        assert atmo is not None
        data.episodes = EpisodeCoordinator(hass, entry, atmo, address)
        await data.episodes.async_config_entry_first_refresh()
    if MODULE_POLLEN in data.modules:
        assert atmo is not None
        data.pollen = PollenCoordinator(hass, entry, client)
        data.pollen_index = PollenIndexCoordinator(hass, entry, atmo, address)
        await data.pollen.async_config_entry_first_refresh()
        await data.pollen_index.async_config_entry_first_refresh()
        _sync_pollen_entities(hass, entry)
    if MODULE_TRANSPORT in data.modules:
        data.transport = TransportCoordinator(hass, entry, client)
        await data.transport.async_config_entry_first_refresh()
    if MODULE_WORKS in data.modules:
        data.works = WorksCoordinator(
            hass, entry, client, address.latitude, address.longitude
        )
        await data.works.async_config_entry_first_refresh()
    if MODULE_DROPOFF in data.modules:
        data.dropoff = DropoffCoordinator(
            hass, entry, client, address.latitude, address.longitude
        )
        await data.dropoff.async_config_entry_first_refresh()
    if MODULE_PARKING in data.modules:
        data.parking = ParkingCoordinator(hass, entry, client)
        await data.parking.async_config_entry_first_refresh()
    entry.runtime_data = data
    if data.collections and data.recycling:
        data.collections.async_start_midnight_refresh()
        data.recycling.async_start_clock()
    if data.air:
        data.air.async_start_midnight_refresh()
    if data.pollen_index:
        data.pollen_index.async_start_midnight_refresh()
    if data.episodes:
        data.episodes.async_start_midnight_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, _platforms(entry))
    if data.air or data.pollen or data.episodes:
        await async_rename_entities(
            hass,
            entry,
            {s.key: s.name for s in data.pollen.data.species} if data.pollen else {},
        )
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_migrate_entry(
    hass: HomeAssistant, entry: DataAngersConfigEntry
) -> bool:
    """Version 2 (0.5.0): modules and stops become device subentries."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        async_migrate_to_devices(hass, entry)
        hass.config_entries.async_update_entry(entry, options={}, version=2)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DataAngersConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, _platforms(entry))


async def _async_update_listener(
    hass: HomeAssistant, entry: DataAngersConfigEntry
) -> None:
    """Reload the entry when a device is added, changed or removed."""
    await hass.config_entries.async_reload(entry.entry_id)


def _sync_pollen_entities(hass: HomeAssistant, entry: DataAngersConfigEntry) -> None:
    """Remove the pollen binary sensors of species no longer chosen.

    A binary sensor is created for each species ticked in the settings of the
    Pollen device; the "species in emission" sensor covers all of them.
    """
    registry = er.async_get(hass)
    chosen = set(subentry_settings(entry, KIND_POLLEN).get(CONF_POLLEN_SPECIES, []))
    prefix = f"{entry.unique_id}_pollen_"
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if (
            entity.domain == "binary_sensor"
            and entity.unique_id.startswith(prefix)
            and entity.unique_id.removeprefix(prefix) not in chosen
        ):
            registry.async_remove(entity.entity_id)
