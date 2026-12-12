"""Sensors of the Data Angers waste module."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DataAngersConfigEntry
from .const import CATEGORY_ICONS, UPCOMING_DATES
from .coordinator import CollectionCoordinator, RecyclingCoordinator
from .entity import WasteEntity, category_name

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of the waste module."""
    data = entry.runtime_data
    entities: list[SensorEntity] = []
    if data.collections:
        entities.extend(
            NextCollectionSensor(data.collections, entry, category)
            for category in data.collections.data.categories
        )
    if data.recycling:
        entities.append(RecyclingNextChangeSensor(data.recycling, entry))
    async_add_entities(entities)


class NextCollectionSensor(WasteEntity[CollectionCoordinator], SensorEntity):
    """Date of the next collection of a category."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(
        self,
        coordinator: CollectionCoordinator,
        entry: DataAngersConfigEntry,
        category: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, f"next_collection_{category.lower()}")
        self._category = category
        key, placeholders = category_name(category)
        self._attr_translation_key = f"next_collection_{key}"
        self._attr_translation_placeholders = placeholders
        self._attr_icon = CATEGORY_ICONS.get(category, "mdi:delete-empty-outline")

    @property
    def native_value(self) -> date | None:
        """The next collection day, today included."""
        upcoming = self.coordinator.data.upcoming(self._category, dt_util.now().date())
        return upcoming[0].day if upcoming else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Next dates, days left, and whether the next one is shifted."""
        today = dt_util.now().date()
        upcoming = self.coordinator.data.upcoming(self._category, today)
        return {
            "next_dates": [c.day.isoformat() for c in upcoming[:UPCOMING_DATES]],
            "days_until": (upcoming[0].day - today).days if upcoming else None,
            "exception": upcoming[0].exception if upcoming else None,
            "sectors": [
                s.label
                for s in self.coordinator.data.sectors
                if s.category == self._category
            ],
        }


class RecyclingNextChangeSensor(WasteEntity[RecyclingCoordinator], SensorEntity):
    """Next opening of the recycling centre when closed, next closing when open."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "recycling_centre_next_change"

    def __init__(
        self, coordinator: RecyclingCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, "recycling_centre_next_change")

    @property
    def native_value(self) -> datetime | None:
        """Time of the next change."""
        return self.coordinator.data.next_change(dt_util.now())
