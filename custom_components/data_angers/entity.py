"""Base entities of the Data Angers modules."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from . import DataAngersConfigEntry
from .const import CATEGORY_KEYS, DOMAIN, MODULE_AIR, MODULE_POLLEN, MODULE_WASTE

# Publisher of each module's data, shown as the device manufacturer.
_PUBLISHERS = {
    MODULE_WASTE: ("Angers Loire Métropole", "https://data.angers.fr"),
    MODULE_AIR: ("Air Pays de la Loire", "https://www.airpl.org"),
    MODULE_POLLEN: ("Air Pays de la Loire", "https://www.airpl.org"),
}


def module_device(entry: DataAngersConfigEntry, module: str) -> DeviceInfo:
    """The device grouping the entities of a module."""
    manufacturer, url = _PUBLISHERS[module]
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{module}")},
        translation_key=module,
        manufacturer=manufacturer,
        model="data.angers.fr",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url=url,
    )


class DataAngersEntity[CoordinatorT: DataUpdateCoordinator](
    CoordinatorEntity[CoordinatorT]
):
    """An entity of a Data Angers module."""

    _attr_has_entity_name = True
    _module: str

    def __init__(
        self, coordinator: CoordinatorT, entry: DataAngersConfigEntry, key: str
    ) -> None:
        """Initialise the entity; key is unique within the config entry."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = module_device(entry, self._module)


class WasteEntity[CoordinatorT: DataUpdateCoordinator](DataAngersEntity[CoordinatorT]):
    """An entity of the waste module."""

    _module = MODULE_WASTE


class AirEntity[CoordinatorT: DataUpdateCoordinator](DataAngersEntity[CoordinatorT]):
    """An entity of the air quality module."""

    _module = MODULE_AIR


class PollenEntity[CoordinatorT: DataUpdateCoordinator](DataAngersEntity[CoordinatorT]):
    """An entity of the pollen module."""

    _module = MODULE_POLLEN


def category_name(category: str) -> tuple[str, dict[str, str]]:
    """Translation key suffix and placeholders of a waste category."""
    if category in CATEGORY_KEYS:
        return CATEGORY_KEYS[category], {}
    return "other", {"category": category}
