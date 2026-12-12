"""Base entities of the Data Angers modules."""

from __future__ import annotations

from collections.abc import Iterable

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)
from homeassistant.util import slugify

from . import DataAngersConfigEntry
from .const import (
    CATEGORY_KEYS,
    CONF_PARKING,
    CONF_STOP_NAME,
    DOMAIN,
    MODULE_AIR,
    MODULE_DROPOFF,
    MODULE_POLLEN,
    MODULE_WASTE,
)
from .parking import CarPark, ParkingCoordinator
from .transport import StopData, TransportCoordinator, stop_uid
from .works import Works, WorksCoordinator

# Publisher of each module's data, shown as the device manufacturer.
_PUBLISHERS = {
    MODULE_WASTE: ("Angers Loire Métropole", "https://data.angers.fr"),
    MODULE_AIR: ("Air Pays de la Loire", "https://www.airpl.org"),
    MODULE_POLLEN: ("Air Pays de la Loire", "https://www.airpl.org"),
    MODULE_DROPOFF: (
        "Angers Loire Métropole",
        "https://data.angers.fr/explore/dataset/point-apport-volontaire-dechets",
    ),
}
# Model of each module's device (data.angers.fr by default): the cards pick
# their device by it.
_MODELS = {MODULE_DROPOFF: "Points d'apport volontaire"}


def module_device(entry: DataAngersConfigEntry, module: str) -> DeviceInfo:
    """The device grouping the entities of a module."""
    manufacturer, url = _PUBLISHERS[module]
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{module}")},
        translation_key=module,
        manufacturer=manufacturer,
        model=_MODELS.get(module, "data.angers.fr"),
        entry_type=DeviceEntryType.SERVICE,
        configuration_url=url,
    )


def add_module_entities(
    entry: DataAngersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    entities: Iterable[DataAngersEntity],
) -> None:
    """Add the entities of the place, each with the subentry of its device."""
    by_module: dict[str, list[DataAngersEntity]] = {}
    for entity in entities:
        by_module.setdefault(entity.module, []).append(entity)
    for module, found in by_module.items():
        async_add_entities(
            found, config_subentry_id=entry.runtime_data.subentry_of.get(module)
        )


class DataAngersEntity[CoordinatorT: DataUpdateCoordinator](
    CoordinatorEntity[CoordinatorT]
):
    """An entity of a Data Angers module."""

    _attr_has_entity_name = True
    _module: str

    @property
    def module(self) -> str:
        """Module whose device holds the entity."""
        return self._module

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


class DropoffEntity[CoordinatorT: DataUpdateCoordinator](
    DataAngersEntity[CoordinatorT]
):
    """An entity of the drop-off points device."""

    _module = MODULE_DROPOFF


class TransportEntity(CoordinatorEntity[TransportCoordinator]):
    """An entity of a followed Irigo stop: one device per stop."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: TransportCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
        key: str,
    ) -> None:
        """Initialise the entity; key is unique within the stop."""
        super().__init__(coordinator)
        self._subentry_id = subentry_id
        subentry = coordinator.stops[subentry_id]
        name = subentry.data[CONF_STOP_NAME]
        uid = stop_uid(subentry)
        self._attr_unique_id = f"{entry.unique_id}_irigo_{uid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_irigo_{uid}")},
            translation_key="irigo_stop",
            translation_placeholders={"stop": name},
            manufacturer="Irigo",
            model="GTFS / GTFS-RT",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.irigo.fr",
        )

    @property
    def stop(self) -> StopData | None:
        """Data of the stop, or None if not refreshed yet."""
        data = self.coordinator.data
        return data.stops.get(self._subentry_id) if data else None

    @property
    def available(self) -> bool:
        """Unavailable while the stop is missing from the timetable."""
        stop = self.stop
        return super().available and stop is not None and stop.area is not None


class ParkingEntity(CoordinatorEntity[ParkingCoordinator]):
    """An entity of a followed car park: one device per car park."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ParkingCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
        key: str,
    ) -> None:
        """Initialise the entity; key is unique within the car park."""
        super().__init__(coordinator)
        self._subentry_id = subentry_id
        subentry = coordinator.parkings[subentry_id]
        name = subentry.data[CONF_PARKING]
        self._attr_unique_id = f"{entry.unique_id}_parking_{slugify(name)}_{key}"
        park = self.park
        url = park.info.url if park and park.info else None
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_parking_{subentry_id}")},
            name=parking_device_name(subentry.title),
            manufacturer="ALTER",
            model="data.angers.fr",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=url
            or "https://data.angers.fr/explore/dataset/parking-angers",
        )

    @property
    def park(self) -> CarPark | None:
        """Live data of the car park, or None if it is missing."""
        data = self.coordinator.data
        return data.parks.get(self._subentry_id) if data else None

    @property
    def available(self) -> bool:
        """Unavailable while the car park is missing from the live data."""
        park = self.park
        return super().available and park is not None and park.free is not None


class WorksEntity(CoordinatorEntity[WorksCoordinator]):
    """An entity of a Works device: one device per place or zone followed."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: WorksCoordinator,
        entry: DataAngersConfigEntry,
        subentry_id: str,
        key: str,
    ) -> None:
        """Initialise the entity; key is unique within the device."""
        super().__init__(coordinator)
        self._subentry_id = subentry_id
        subentry = coordinator.devices[subentry_id]
        self._attr_unique_id = f"{entry.unique_id}_works_{subentry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_works_{subentry_id}")},
            name=subentry.title,
            manufacturer="Ville d'Angers",
            model="Info Travaux",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://data.angers.fr/explore/dataset/info-travaux",
        )

    @property
    def works(self) -> list[Works] | None:
        """Works not over yet, closest first (None: the zone is missing)."""
        data = self.coordinator.data
        return data.works.get(self._subentry_id) if data else None

    @property
    def available(self) -> bool:
        """Unavailable while the zone followed is missing."""
        return super().available and self.works is not None


def parking_device_name(title: str) -> str:
    """ "Parking du Ralliement", or "Parking Berges De Maine"."""
    return title if title.lower().startswith("parking") else f"Parking {title}"


def category_name(category: str) -> tuple[str, dict[str, str]]:
    """Translation key suffix and placeholders of a waste category."""
    if category in CATEGORY_KEYS:
        return CATEGORY_KEYS[category], {}
    return "other", {"category": category}
