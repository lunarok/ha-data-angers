"""Base entity of the Data Angers waste module."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from . import DataAngersConfigEntry
from .const import CATEGORY_KEYS, DOMAIN, MODULE_WASTE


def waste_device(entry: DataAngersConfigEntry) -> DeviceInfo:
    """The device grouping the entities of the waste module."""
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{MODULE_WASTE}")},
        translation_key=MODULE_WASTE,
        manufacturer="Angers Loire Métropole",
        model="data.angers.fr",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://data.angers.fr",
    )


class WasteEntity[CoordinatorT: DataUpdateCoordinator](CoordinatorEntity[CoordinatorT]):
    """An entity of the waste module."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: CoordinatorT, entry: DataAngersConfigEntry, key: str
    ) -> None:
        """Initialise the entity; key is unique within the config entry."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = waste_device(entry)


def category_name(category: str) -> tuple[str, dict[str, str]]:
    """Translation key suffix and placeholders of a waste category."""
    if category in CATEGORY_KEYS:
        return CATEGORY_KEYS[category], {}
    return "other", {"category": category}
