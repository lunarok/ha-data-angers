"""Binary sensors of the Data Angers modules."""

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
from .api import PollenSpecies
from .const import CATEGORY_ICONS, CONF_POLLEN_SPECIES, KIND_POLLEN
from .coordinator import (
    CollectionCoordinator,
    EpisodeCoordinator,
    PollenCoordinator,
    PollenIndexCoordinator,
    RecyclingCoordinator,
)
from .devices import subentry_settings
from .entity import (
    AirEntity,
    ParkingEntity,
    PollenEntity,
    TransportEntity,
    WasteEntity,
    WorksEntity,
    add_module_entities,
    category_name,
)
from .irigo import Alert, Timetable
from .parking import ParkingCoordinator
from .transport import TransportCoordinator
from .works import TRAFFIC_RANK, WorksCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of the enabled modules."""
    data = entry.runtime_data
    entities: list[BinarySensorEntity] = []
    if data.collections:
        for category in data.collections.data.categories:
            entities.append(CollectionDaySensor(data.collections, entry, category, 0))
            entities.append(CollectionDaySensor(data.collections, entry, category, 1))
    if data.recycling:
        entities.append(RecyclingOpenSensor(data.recycling, entry))
    if data.episodes:
        entities.append(PollutionEpisodeSensor(data.episodes, entry, 0))
        entities.append(PollutionEpisodeSensor(data.episodes, entry, 1))
    if data.pollen_index:
        entities.append(PollenAlertSensor(data.pollen_index, entry))
    if data.pollen:
        chosen = set(subentry_settings(entry, KIND_POLLEN).get(CONF_POLLEN_SPECIES, []))
        entities.extend(
            PollenSpeciesSensor(data.pollen, entry, species)
            for species in data.pollen.data.species
            if species.key in chosen
        )
    add_module_entities(entry, async_add_entities, entities)
    if data.transport:
        for subentry_id in data.transport.stops:
            async_add_entities(
                [DisruptionSensor(data.transport, entry, subentry_id)],
                config_subentry_id=subentry_id,
            )
    if data.works:
        for subentry_id in data.works.devices:
            async_add_entities(
                [WorksTrafficSensor(data.works, entry, subentry_id)],
                config_subentry_id=subentry_id,
            )
    if data.parking:
        for subentry_id in data.parking.parkings:
            async_add_entities(
                [ParkingFullSensor(data.parking, entry, subentry_id)],
                config_subentry_id=subentry_id,
            )


def alert_attributes(alert: Alert, timetable: Timetable) -> dict[str, Any]:
    """A disruption, as shown in the attributes."""
    starts = [start for start, _ in alert.periods if start]
    ends = [end for _, end in alert.periods if end]
    return {
        "title": alert.header,
        "description": alert.description,
        "url": alert.url,
        "effect": alert.effect,
        "cause": alert.cause,
        "lines": sorted(
            (
                timetable.routes[r].short_name
                for r in alert.route_ids
                if r in timetable.routes
            ),
            key=lambda name: (
                not name.isdigit(),
                int(name) if name.isdigit() else 0,
                name,
            ),
        ),
        "start": min(starts).isoformat() if starts else None,
        "end": max(ends).isoformat() if ends else None,
    }


class DisruptionSensor(TransportEntity, BinarySensorEntity):
    """Whether a disruption announced by Irigo concerns the followed lines."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_translation_key = "disruption"

    def __init__(
        self,
        coordinator: TransportCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "disruption")

    @property
    def is_on(self) -> bool | None:
        """Whether a disruption is in force now."""
        stop = self.stop
        return bool(stop.alerts) if stop else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Disruptions in force, then the ones of the next days."""
        stop = self.stop
        if stop is None:
            return {}
        timetable = self.coordinator.data.timetable
        return {
            "alerts": [alert_attributes(a, timetable) for a in stop.alerts],
            "upcoming": [alert_attributes(a, timetable) for a in stop.upcoming_alerts],
        }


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


_GROUP_ICONS = {"Arbre": "mdi:tree", "Graminée": "mdi:grass"}


class PollenSpeciesSensor(PollenEntity[PollenCoordinator], BinarySensorEntity):
    """Whether a species of the pollinarium sentinelle is emitting pollen."""

    _attr_translation_key = "pollen_species"

    def __init__(
        self,
        coordinator: PollenCoordinator,
        entry: DataAngersConfigEntry,
        species: PollenSpecies,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, f"pollen_{species.key}")
        self._key = species.key
        self._attr_translation_placeholders = {"species": species.name}
        self._attr_icon = _GROUP_ICONS.get(species.group, "mdi:flower-pollen")

    @property
    def available(self) -> bool:
        """Unavailable if the species left the pollinarium."""
        return super().available and self.coordinator.data.get(self._key) is not None

    @property
    def is_on(self) -> bool | None:
        """Whether the species is emitting pollen."""
        species = self.coordinator.data.get(self._key)
        return species.emitting if species else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Latin name, group and the label of the pollinarium."""
        species = self.coordinator.data.get(self._key)
        if species is None:
            return {}
        return {
            "latin_name": species.latin_name,
            "group": species.group,
            "status": species.label,
        }


class PollutionEpisodeSensor(AirEntity[EpisodeCoordinator], BinarySensorEntity):
    """Whether a prefectoral pollution procedure applies today or tomorrow.

    On for an information-recommendation or an alert procedure, for any
    pollutant, in the department of the address (Atmo Data).
    """

    def __init__(
        self,
        coordinator: EpisodeCoordinator,
        entry: DataAngersConfigEntry,
        offset: int,
    ) -> None:
        """Initialise the sensor; offset 0 is today, 1 tomorrow."""
        key = "pollution_episode" + ("_tomorrow" if offset else "")
        super().__init__(coordinator, entry, key)
        self._attr_translation_key = key
        self._offset = offset
        self._attr_icon = "mdi:smog"

    @property
    def is_on(self) -> bool | None:
        """Whether a procedure applies; unknown before the forecast is out."""
        day = self.coordinator.day(self._offset)
        if day is None or day.level is None:
            return None
        return day.level != "none"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Worst procedure, pollutants concerned, department and dates."""
        day = self.coordinator.day(self._offset)
        if day is None:
            return {"date": None}
        updated = max((e.updated for e in day.episodes if e.updated), default=None)
        return {
            "level": day.level,
            "pollutants": sorted({e.pollutant for e in day.active}),
            "zone": next((e.zone for e in day.episodes if e.zone), None),
            "date": day.day.isoformat(),
            "updated": updated.isoformat() if updated else None,
        }


class PollenAlertSensor(PollenEntity[PollenIndexCoordinator], BinarySensorEntity):
    """Whether Atmo France raises a pollen alert today for the commune."""

    _attr_translation_key = "pollen_alert"
    _attr_icon = "mdi:flower-pollen-outline"

    def __init__(
        self, coordinator: PollenIndexCoordinator, entry: DataAngersConfigEntry
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, "pollen_alert")

    @property
    def is_on(self) -> bool | None:
        """Whether the alert is on; unknown without today's index."""
        forecast = self.coordinator.forecast(0)
        return forecast.alert if forecast else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Day of the index."""
        forecast = self.coordinator.forecast(0)
        return {"date": forecast.day.isoformat() if forecast else None}


class ParkingFullSensor(ParkingEntity, BinarySensorEntity):
    """Whether a car park has no free space left."""

    _attr_translation_key = "parking_full"

    def __init__(
        self,
        coordinator: ParkingCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "full")

    @property
    def is_on(self) -> bool | None:
        """Full when no space is free."""
        park = self.park
        return park.free <= 0 if park and park.free is not None else None


class WorksTrafficSensor(WorksEntity, BinarySensorEntity):
    """Whether works in progress slow down or divert the traffic."""

    _attr_translation_key = "works_traffic"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(
        self,
        coordinator: WorksCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, entry, subentry_id, "traffic")

    def _worst(self) -> str | None:
        now = dt_util.utcnow()
        found = [
            w.traffic
            for w in self.works or []
            if w.in_progress(now) and w.traffic in TRAFFIC_RANK
        ]
        return max(found, key=TRAFFIC_RANK.__getitem__, default=None)

    @property
    def is_on(self) -> bool | None:
        """On when a work in progress slows down or diverts the traffic."""
        if self.works is None:
            return None
        return TRAFFIC_RANK.get(self._worst() or "normal", 0) > 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The worst impact: normal, slow or deviated."""
        return {"traffic": self._worst()}
