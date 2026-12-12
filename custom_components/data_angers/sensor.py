"""Sensors of the Data Angers modules."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import DataAngersConfigEntry
from .api import AirIndex, PollenLevel
from .const import (
    AIR_LEVELS,
    CATEGORY_ICONS,
    DROPOFF_TYPES,
    POLLEN_CONCENTRATION_UNIT,
    POLLEN_LEVELS,
    POLLEN_TAXA,
    POLLUTANTS,
    UPCOMING_DATES,
)
from .coordinator import (
    AirQualityCoordinator,
    CollectionCoordinator,
    PollenCoordinator,
    PollenIndexCoordinator,
    RecyclingCoordinator,
)
from .dropoff import DropoffCoordinator, DropoffPoint
from .entity import (
    AirEntity,
    DropoffEntity,
    ParkingEntity,
    PollenEntity,
    TransportEntity,
    WasteEntity,
    WorksEntity,
    add_module_entities,
    category_name,
)
from .irigo import Departure, Line, Timetable
from .parking import CarPark, ParkingCoordinator
from .transport import TransportCoordinator
from .works import WorksCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of the enabled modules."""
    data = entry.runtime_data
    entities: list[SensorEntity] = []
    if data.collections:
        entities.extend(
            NextCollectionSensor(data.collections, entry, category)
            for category in data.collections.data.categories
        )
    if data.recycling:
        entities.append(RecyclingNextChangeSensor(data.recycling, entry))
    if data.air:
        for offset in (0, 1):
            entities.append(AirQualitySensor(data.air, entry, offset, None))
            entities.extend(
                AirQualitySensor(data.air, entry, offset, pollutant)
                for pollutant in POLLUTANTS
            )
        entities.append(AirQualityValueSensor(data.air, entry))
    if data.pollen:
        entities.append(PollenEmittingSensor(data.pollen, entry))
    if data.pollen_index:
        for offset in (0, 1):
            entities.append(PollenIndexSensor(data.pollen_index, entry, offset, None))
            entities.extend(
                PollenIndexSensor(data.pollen_index, entry, offset, taxon)
                for taxon in POLLEN_TAXA
            )
        entities.append(PollenIndexSensor(data.pollen_index, entry, 2, None))
        entities.append(PollenIndexValueSensor(data.pollen_index, entry))
        entities.extend(
            PollenConcentrationSensor(data.pollen_index, entry, taxon)
            for taxon in POLLEN_TAXA
        )
    if data.dropoff:
        entities.extend(
            DropoffSensor(data.dropoff, entry, kind) for kind in DROPOFF_TYPES
        )
    add_module_entities(entry, async_add_entities, entities)
    if data.transport:
        _add_transport_sensors(data.transport, entry, async_add_entities)
    if data.works:
        for subentry_id in data.works.devices:
            async_add_entities(
                [
                    WorksInProgressSensor(data.works, entry, subentry_id),
                    WorksUpcomingSensor(data.works, entry, subentry_id),
                ],
                config_subentry_id=subentry_id,
            )
    if data.parking:
        for subentry_id in data.parking.parkings:
            async_add_entities(
                [
                    ParkingFreeSensor(data.parking, entry, subentry_id),
                    ParkingOccupancySensor(data.parking, entry, subentry_id),
                ],
                config_subentry_id=subentry_id,
            )


def _add_transport_sensors(
    coordinator: TransportCoordinator,
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """One device per followed stop: next departure, then one sensor per line."""
    for subentry_id in coordinator.stops:
        stop = coordinator.data.stops.get(subentry_id)
        entities: list[SensorEntity] = [
            StopDepartureSensor(coordinator, entry, subentry_id)
        ]
        if stop is not None:
            entities.extend(
                LineDepartureSensor(coordinator, entry, subentry_id, line)
                for line in stop.lines
            )
        async_add_entities(entities, config_subentry_id=subentry_id)


def departure_attributes(
    departure: Departure, timetable: Timetable, *, with_line: bool
) -> dict[str, Any]:
    """A departure, as shown in the attributes."""
    delay = departure.delay
    attributes: dict[str, Any] = {}
    if with_line:
        route = timetable.routes.get(departure.route_id)
        attributes["line"] = route.short_name if route else departure.route_id
    attributes.update(
        destination=departure.headsign,
        time=departure.expected.isoformat(),
        scheduled=departure.scheduled.isoformat() if departure.scheduled else None,
        delay=round(delay / 60) if delay is not None else None,
        realtime=departure.realtime,
    )
    return attributes


class StopDepartureSensor(TransportEntity, SensorEntity):
    """Next departure from the stop, all followed lines together."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "next_departure"

    def __init__(
        self,
        coordinator: TransportCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "next_departure")

    @property
    def native_value(self) -> datetime | None:
        """Time of the next departure."""
        stop = self.stop
        return stop.departures[0].expected if stop and stop.departures else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Next departures, lines, real time."""
        stop = self.stop
        if stop is None:
            return {}
        timetable = self.coordinator.data.timetable
        first = stop.departures[0] if stop.departures else None
        attributes = (
            departure_attributes(first, timetable, with_line=True) if first else {}
        )
        attributes.pop("time", None)
        return {
            **attributes,
            "departures": [
                departure_attributes(d, timetable, with_line=True)
                for d in stop.departures
            ],
            "stop_ids": list(stop.area.stop_ids) if stop.area else [],
            "latitude": stop.area.latitude if stop.area else None,
            "longitude": stop.area.longitude if stop.area else None,
            "realtime_feed": self.coordinator.data.realtime,
        }


class LineDepartureSensor(TransportEntity, SensorEntity):
    """Next departure of one line in one direction."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_translation_key = "line_departure"

    def __init__(
        self,
        coordinator: TransportCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
        line: Line,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, f"line_{line.key}")
        self._key = line.key
        route = coordinator.data.timetable.routes.get(line.route_id)
        self._route = route
        self._attr_translation_placeholders = {
            "line": route.short_name if route else line.route_id,
            "destination": line.destination,
        }
        self._attr_icon = "mdi:tram" if route and route.is_tram else "mdi:bus"

    @property
    def _departures(self) -> list[Departure]:
        stop = self.stop
        return stop.by_line.get(self._key, []) if stop else []

    @property
    def native_value(self) -> datetime | None:
        """Time of the next departure."""
        departures = self._departures
        return departures[0].expected if departures else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Next departures of the line, delay, real time, colours."""
        timetable = self.coordinator.data.timetable
        departures = self._departures
        first = (
            departure_attributes(departures[0], timetable, with_line=False)
            if departures
            else {}
        )
        first.pop("time", None)
        return {
            "line": self._attr_translation_placeholders["line"],
            **first,
            "departures": [
                departure_attributes(d, timetable, with_line=False) for d in departures
            ],
            "line_name": self._route.long_name if self._route else None,
            "line_color": self._route.color if self._route else None,
            "line_text_color": self._route.text_color if self._route else None,
        }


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


class AirQualitySensor(AirEntity[AirQualityCoordinator], SensorEntity):
    """Air quality index, or the sub-index of a pollutant, today or tomorrow."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(
        self,
        coordinator: AirQualityCoordinator,
        entry: DataAngersConfigEntry,
        offset: int,
        pollutant: str | None,
    ) -> None:
        """Initialise the sensor; pollutant None is the overall index."""
        key = "air_quality" + (f"_{pollutant}" if pollutant else "")
        if offset:
            key += "_tomorrow"
        super().__init__(coordinator, entry, key)
        self._attr_translation_key = key
        self._attr_options = list(AIR_LEVELS.values())
        self._offset = offset
        self._pollutant = pollutant
        self._attr_icon = "mdi:air-filter" if pollutant else "mdi:leaf"
        # The overall index of today and tomorrow are enabled; the 5
        # sub-indices of tomorrow are there for those who want them.
        self._attr_entity_registry_enabled_default = not (pollutant and offset)

    def _index(self) -> AirIndex | None:
        forecast = self.coordinator.forecast(self._offset)
        if forecast is None:
            return None
        if self._pollutant is None:
            return forecast.index
        return forecast.pollutants.get(self._pollutant)

    @property
    def native_value(self) -> str | None:
        """The level: good, medium, degraded..."""
        index = self._index()
        return index.level if index else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Numeric value (1 to 6, 7 for an event), colour and day."""
        index = self._index()
        forecast = self.coordinator.forecast(self._offset)
        attributes: dict[str, Any] = {
            "value": index.value if index else None,
            "color": index.color if index else None,
            "date": forecast.day.isoformat() if forecast else None,
        }
        if self._pollutant is None:
            attributes["updated"] = (
                forecast.updated.isoformat() if forecast and forecast.updated else None
            )
        return attributes


class PollenEmittingSensor(PollenEntity[PollenCoordinator], SensorEntity):
    """Number of species of the pollinarium emitting pollen now."""

    _attr_translation_key = "pollen_emitting"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:flower-pollen"

    def __init__(
        self, coordinator: PollenCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, "pollen_emitting")

    @property
    def native_value(self) -> int:
        """Number of species emitting pollen."""
        return len(self.coordinator.data.emitting)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Species emitting pollen, by name, and when the data last changed."""
        data = self.coordinator.data
        return {
            "species": [s.name for s in data.emitting],
            "groups": sorted({s.group for s in data.emitting if s.group}),
            "updated": data.updated.isoformat() if data.updated else None,
        }


_DAY_SUFFIXES = {0: "", 1: "_tomorrow", 2: "_day_after"}

_TAXON_ICONS = {"alder": "mdi:tree", "birch": "mdi:tree", "olive": "mdi:tree"}


class PollenIndexSensor(PollenEntity[PollenIndexCoordinator], SensorEntity):
    """Pollen index of the commune, or of one taxon, today or tomorrow."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(
        self,
        coordinator: PollenIndexCoordinator,
        entry: DataAngersConfigEntry,
        offset: int,
        taxon: str | None,
    ) -> None:
        """Initialise the sensor; taxon None is the overall index."""
        key = "pollen_index" + (f"_{taxon}" if taxon else "")
        key += _DAY_SUFFIXES[offset]
        super().__init__(coordinator, entry, key)
        self._attr_translation_key = key
        self._attr_options = list(POLLEN_LEVELS.values())
        self._offset = offset
        self._taxon = taxon
        self._attr_icon = _TAXON_ICONS.get(taxon or "", "mdi:flower-pollen")
        # Tomorrow's taxa and the day after are there for those who want them.
        self._attr_entity_registry_enabled_default = not (taxon and offset) and (
            offset < 2
        )

    def _level(self) -> PollenLevel | None:
        forecast = self.coordinator.forecast(self._offset)
        if forecast is None:
            return None
        if self._taxon is None:
            return forecast.index
        return forecast.taxa.get(self._taxon)

    @property
    def native_value(self) -> str | None:
        """The level: very_low, low, moderate..."""
        level = self._level()
        return level.level if level else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Numeric value (1 to 6), and more for the overall index."""
        level = self._level()
        forecast = self.coordinator.forecast(self._offset)
        attributes: dict[str, Any] = {
            "value": level.value if level else None,
            "date": forecast.day.isoformat() if forecast else None,
        }
        if self._taxon is not None:
            attributes["concentration"] = level.concentration if level else None
            attributes["concentration_unit"] = POLLEN_CONCENTRATION_UNIT
        elif forecast is not None:
            # At "very low", Atmo France names every taxon: none stands out.
            attributes["responsible"] = (
                forecast.responsible if (forecast.index.value or 0) > 1 else []
            )
            attributes["alert"] = forecast.alert
            attributes["source"] = forecast.source
            attributes["updated"] = (
                forecast.updated.isoformat() if forecast.updated else None
            )
        return attributes


class AirQualityValueSensor(AirEntity[AirQualityCoordinator], SensorEntity):
    """Today's air quality index as a number (1 to 6, 7 for an event).

    For long-term statistics: an enum sensor has none. Disabled by default.
    """

    _attr_translation_key = "air_quality_value"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:leaf"
    _attr_entity_registry_enabled_default = False

    def __init__(
        self, coordinator: AirQualityCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, "air_quality_value")

    @property
    def native_value(self) -> int | None:
        """The index of today."""
        forecast = self.coordinator.forecast(0)
        return forecast.index.value if forecast else None


class PollenIndexValueSensor(PollenEntity[PollenIndexCoordinator], SensorEntity):
    """Today's pollen index as a number (1 to 6), for statistics.

    Disabled by default.
    """

    _attr_translation_key = "pollen_index_value"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:flower-pollen"
    _attr_entity_registry_enabled_default = False

    def __init__(
        self, coordinator: PollenIndexCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, "pollen_index_value")

    @property
    def native_value(self) -> int | None:
        """The index of today."""
        forecast = self.coordinator.forecast(0)
        return forecast.index.value if forecast else None


class PollenConcentrationSensor(PollenEntity[PollenIndexCoordinator], SensorEntity):
    """Today's modelled concentration of a pollen, in grains/m³.

    No device class: pollen grains are neither a gas nor particulate matter.
    """

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = POLLEN_CONCENTRATION_UNIT
    _attr_suggested_display_precision = 1

    def __init__(
        self,
        coordinator: PollenIndexCoordinator,
        entry: DataAngersConfigEntry,
        taxon: str,
    ) -> None:
        """Initialise the sensor."""
        key = f"pollen_concentration_{taxon}"
        super().__init__(coordinator, entry, key)
        self._attr_translation_key = key
        self._taxon = taxon
        self._attr_icon = _TAXON_ICONS.get(taxon, "mdi:flower-pollen")

    @property
    def native_value(self) -> float | None:
        """Concentration of today."""
        forecast = self.coordinator.forecast(0)
        if forecast is None:
            return None
        level = forecast.taxa.get(self._taxon)
        return level.concentration if level else None


def parking_attributes(park: CarPark | None) -> dict[str, Any]:
    """Description of a car park, as shown in the attributes."""
    if park is None:
        return {}
    info = park.info
    if info is None:
        return {"parking": park.name}
    height = info.max_height
    if height is not None and height > 10:  # The portal gives centimetres.
        height = height / 100
    return {
        "parking": park.name,
        "capacity": info.capacity,
        "address": info.address,
        "latitude": info.latitude,
        "longitude": info.longitude,
        "free_of_charge": info.free_of_charge,
        "disabled_spaces": info.disabled_spaces,
        "charging_spaces": info.charging_spaces,
        "max_height": height,
        "prices": info.prices,
        "url": info.url,
    }


class ParkingFreeSensor(ParkingEntity, SensorEntity):
    """Free spaces of a car park, in real time."""

    # The unit ("places", "spaces") comes from the translations.
    _attr_translation_key = "parking_free"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator: ParkingCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "free")

    @property
    def native_value(self) -> int | None:
        """Free spaces."""
        park = self.park
        return park.free if park else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Capacity, address, prices and when the data last changed."""
        data = self.coordinator.data
        updated = data.updated if data else None
        return {
            **parking_attributes(self.park),
            "updated": updated.isoformat() if updated else None,
        }


class ParkingOccupancySensor(ParkingEntity, SensorEntity):
    """Share of the spaces taken."""

    _attr_translation_key = "parking_occupancy"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(
        self,
        coordinator: ParkingCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "occupancy")

    @property
    def available(self) -> bool:
        """Only when the capacity of the car park is known."""
        park = self.park
        return super().available and park is not None and park.occupancy is not None

    @property
    def native_value(self) -> int | None:
        """Percentage of the spaces taken."""
        park = self.park
        return park.occupancy if park else None


class WorksInProgressSensor(WorksEntity, SensorEntity):
    """Works in progress within the radius."""

    _attr_translation_key = "works_in_progress"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator: WorksCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "in_progress")

    def _found(self) -> list[Any]:
        now = dt_util.utcnow()
        return [w for w in self.works or [] if w.in_progress(now)]

    @property
    def native_value(self) -> int | None:
        """Number of works in progress."""
        return len(self._found()) if self.works is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The works, closest first, and the area followed."""
        subentry = self.coordinator.devices[self._subentry_id]
        centre = self.coordinator.centre(self._subentry_id)
        return {
            "works": [w.as_dict() for w in self._found()],
            "radius": subentry.data.get("radius"),
            "latitude": centre[0] if centre else None,
            "longitude": centre[1] if centre else None,
        }


class WorksUpcomingSensor(WorksEntity, SensorEntity):
    """Works starting within the next 7 days."""

    _attr_translation_key = "works_upcoming"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator: WorksCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "upcoming")

    def _found(self) -> list[Any]:
        now = dt_util.utcnow()
        found = [w for w in self.works or [] if w.upcoming(now)]
        return sorted(found, key=lambda w: (w.start, w.distance))

    @property
    def native_value(self) -> int | None:
        """Number of works starting soon."""
        return len(self._found()) if self.works is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The works, soonest first."""
        return {"works": [w.as_dict() for w in self._found()]}


_DROPOFF_ICONS = {
    "glass": "mdi:bottle-wine",
    "recycling": "mdi:recycle",
    "household": "mdi:trash-can",
    "biowaste": "mdi:food-apple",
    "textile": "mdi:tshirt-crew",
}


class DropoffSensor(DropoffEntity[DropoffCoordinator], SensorEntity):
    """Distance to the closest drop-off point of a type."""

    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_native_unit_of_measurement = UnitOfLength.METERS
    _attr_suggested_display_precision = 0

    def __init__(
        self, coordinator: DropoffCoordinator, entry: DataAngersConfigEntry, kind: str
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, f"dropoff_{kind}")
        self._kind = kind
        self._attr_translation_key = f"dropoff_{kind}"
        self._attr_icon = _DROPOFF_ICONS[kind]

    @property
    def _points(self) -> list[DropoffPoint]:
        return (self.coordinator.data or {}).get(self._kind, [])

    @property
    def native_value(self) -> int | None:
        """Distance in metres, as the crow flies."""
        points = self._points
        return round(points[0].distance) if points else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The closest point, then the others."""
        points = self._points
        closest = points[0].as_dict() if points else {}
        return {
            "type": self._kind,
            "address": closest.get("address"),
            "commune": closest.get("commune"),
            "latitude": closest.get("latitude"),
            "longitude": closest.get("longitude"),
            "points": [p.as_dict() for p in points],
        }
