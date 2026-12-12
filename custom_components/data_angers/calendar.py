"""Calendar of the collections of the Data Angers waste module."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DataAngersConfigEntry
from .const import CATEGORY_TITLES
from .coordinator import CollectionCoordinator
from .entity import WasteEntity, add_module_entities

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the collection calendar."""
    if entry.runtime_data.collections:
        add_module_entities(
            entry,
            async_add_entities,
            [CollectionCalendar(entry.runtime_data.collections, entry)],
        )


class CollectionCalendar(WasteEntity[CollectionCoordinator], CalendarEntity):
    """All the collections of the address, as all-day events."""

    _attr_translation_key = "collections"

    def __init__(
        self, coordinator: CollectionCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the calendar."""
        super().__init__(coordinator, entry, "collections")

    def _title(self, category: str) -> str:
        language = self.hass.config.language.split("-")[0]
        titles = CATEGORY_TITLES.get(language, CATEGORY_TITLES["en"])
        return titles.get(category, category)

    def _events(self, start: date, end: date) -> list[CalendarEvent]:
        data = self.coordinator.data
        events = [
            CalendarEvent(
                start=collection.day,
                end=collection.day + timedelta(days=1),
                summary=self._title(category),
                description=", ".join(
                    s.label for s in data.sectors if s.sector_id == collection.sector_id
                ),
                uid=f"{collection.sector_id}_{collection.day.isoformat()}",
            )
            for category in data.categories
            for collection in data.days[category]
            if start <= collection.day < end
        ]
        return sorted(events, key=lambda e: (e.start, e.summary))

    @property
    def event(self) -> CalendarEvent | None:
        """The next collection, today included."""
        today = dt_util.now().date()
        events = self._events(today, date.max)
        return events[0] if events else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Collections between two times."""
        start = dt_util.as_local(start_date).date()
        end = dt_util.as_local(end_date).date()
        # An all-day event overlaps the range if its day starts before its end.
        if dt_util.as_local(end_date).time() != datetime.min.time():
            end += timedelta(days=1)
        return self._events(start, end)
