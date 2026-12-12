"""Binary sensors of the Data Angers waste module."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DataAngersConfigEntry
from .const import CATEGORY_ICONS
from .coordinator import CollectionCoordinator, RecyclingCoordinator
from .entity import WasteEntity, category_name

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of the waste module."""
    data = entry.runtime_data
    entities: list[BinarySensorEntity] = []
    if data.collections:
        for category in data.collections.data.categories:
            entities.append(CollectionDaySensor(data.collections, entry, category, 0))
            entities.append(CollectionDaySensor(data.collections, entry, category, 1))
    if data.recycling:
        entities.append(RecyclingOpenSensor(data.recycling, entry))
    async_add_entities(entities)


class CollectionDaySensor(WasteEntity[CollectionCoordinator], BinarySensorEntity):
    """Whether a category is collected today (offset 0) or tomorrow (offset 1)."""

    def __init__(
        self,
        coordinator: CollectionCoordinator,
        entry: DataAngersConfigEntry,
        category: str,
        offset: int,
    ) -> None:
        """Initialise the sensor."""
        when = "today" if offset == 0 else "tomorrow"
        super().__init__(coordinator, entry, f"collection_{when}_{category.lower()}")
        self._category = category
        self._offset = offset
        key, placeholders = category_name(category)
        self._attr_translation_key = f"collection_{when}_{key}"
        self._attr_translation_placeholders = placeholders
        self._attr_icon = CATEGORY_ICONS.get(category, "mdi:delete-empty-outline")

    @property
    def is_on(self) -> bool:
        """Whether the category is collected on that day."""
        day = dt_util.now().date() + timedelta(days=self._offset)
        return self.coordinator.data.on(self._category, day)


class RecyclingOpenSensor(WasteEntity[RecyclingCoordinator], BinarySensorEntity):
    """Whether the recycling centre is open now."""

    _attr_device_class = BinarySensorDeviceClass.OPENING
    _attr_translation_key = "recycling_centre_open"

    def __init__(
        self, coordinator: RecyclingCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, "recycling_centre_open")

    @property
    def is_on(self) -> bool:
        """Whether the centre is open."""
        return self.coordinator.data.is_open(dt_util.now())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The centre, its location and today's hours."""
        centre = self.coordinator.data.centre
        return {
            "name": centre.name,
            "address": centre.address,
            "phone": centre.phone,
            "latitude": centre.latitude,
            "longitude": centre.longitude,
            "today": self.coordinator.data.hours_on(dt_util.now().date()),
        }
