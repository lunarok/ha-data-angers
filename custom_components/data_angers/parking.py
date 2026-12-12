"""Car parks of Angers: free spaces in real time, and their description.

``parking-angers`` gives, every minute, the free spaces of each car park run
by ALTER, under a technical name ("Saint Laud 2"). ``angers_stationnement``
describes the car parks (public name, capacity, address, prices). The portal
gives no key between the two: they are matched by name, plus a few aliases.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import math
import re
from typing import TYPE_CHECKING, Any
import unicodedata

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DataAngersClient, DataAngersError
from .const import (
    CONF_KIND,
    CONF_PARKING,
    DATASET_PARKING_INFO,
    DATASET_PARKING_SPACES,
    DOMAIN,
    KIND_PARKING,
    PARKING_ALIASES,
    SUBENTRY_DEVICE,
)

if TYPE_CHECKING:
    from . import DataAngersConfigEntry

_LOGGER = logging.getLogger(__name__)

PARKING_INTERVAL = timedelta(minutes=5)
INFO_INTERVAL = timedelta(hours=24)

_INFO_FIELDS = (
    "id,nom,adresse,url,gratuit,nb_places,nb_pmr,nb_voitures_electriques,"
    "hauteur_max,xlong,ylat,tarif_1h,tarif_2h,tarif_24h,type_ouvrage,info"
)
# Words left out when comparing names.
_STOP_WORDS = {"parking", "du", "de", "la", "le", "les", "l", "d"}
_NUMBERS = {"2": "ii", "3": "iii"}


@dataclass(frozen=True)
class ParkingInfo:
    """Description of a car park (angers_stationnement)."""

    parking_id: str
    name: str
    address: str | None
    capacity: int | None
    latitude: float | None
    longitude: float | None
    free_of_charge: bool | None
    disabled_spaces: int | None
    charging_spaces: int | None
    max_height: float | None
    url: str | None
    prices: dict[str, float] = field(default_factory=dict)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> ParkingInfo:
        """Build the description from a record of the portal."""
        gratuit = str(record.get("gratuit") or "").upper()
        prices = {
            key: float(record[f"tarif_{key}"])
            for key in ("1h", "2h", "24h")
            if isinstance(record.get(f"tarif_{key}"), int | float)
        }
        return cls(
            parking_id=str(record.get("id") or record.get("nom")),
            name=str(record.get("nom") or ""),
            address=_text(record.get("adresse")),
            capacity=_int(record.get("nb_places")),
            latitude=_float(record.get("ylat")),
            longitude=_float(record.get("xlong")),
            free_of_charge={"VRAI": True, "FAUX": False}.get(gratuit),
            disabled_spaces=_int(record.get("nb_pmr")),
            charging_spaces=_int(record.get("nb_voitures_electriques")),
            max_height=_float(record.get("hauteur_max")),
            url=_text(record.get("url")),
            prices=prices,
        )


def _text(value: Any) -> str | None:
    return str(value).strip() or None if value is not None else None


def _int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _words(name: str) -> tuple[str, ...]:
    """Words of a name, without accents, articles and "Parking"."""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    words = re.split(r"[^a-z0-9]+", text.lower())
    return tuple(
        _NUMBERS.get(word, "saint" if word == "st" else word)
        for word in words
        if word and word not in _STOP_WORDS
    )


def match_info(name: str, infos: list[ParkingInfo]) -> ParkingInfo | None:
    """The description of a live car park, or None if none fits for sure."""
    key = "_".join(_words(name))
    if key in PARKING_ALIASES:
        return next((i for i in infos if i.parking_id == PARKING_ALIASES[key]), None)
    words = _words(name)
    exact = [i for i in infos if _words(i.name) == words]
    if len(exact) == 1:
        return exact[0]
    # "Mitterrand Maine" -> "Saint-Serge Mitterrand Maine", if only one fits.
    wanted = set(words)
    found = [i for i in infos if wanted <= set(_words(i.name))]
    return found[0] if len(found) == 1 else None


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = p2 - p1
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(a))


@dataclass(frozen=True)
class CarPark:
    """A car park with live free spaces."""

    name: str
    free: int | None
    info: ParkingInfo | None

    @property
    def title(self) -> str:
        """Public name when known, else the technical one."""
        return self.info.name if self.info else self.name

    @property
    def occupancy(self) -> int | None:
        """Share of the spaces taken, in percent."""
        capacity = self.info.capacity if self.info else None
        if self.free is None or not capacity:
            return None
        return max(0, min(100, round(100 * (capacity - self.free) / capacity)))


async def async_car_parks(
    client: DataAngersClient, infos: list[ParkingInfo] | None = None
) -> list[CarPark]:
    """Every car park with live data, matched with its description."""
    records = await client.async_records(
        DATASET_PARKING_SPACES, select="nom,disponible", limit=100
    )
    if infos is None:
        infos = await async_parking_infos(client)
    parks = []
    for record in records:
        name = str(record.get("nom") or "").strip()
        if name:
            parks.append(
                CarPark(name, _int(record.get("disponible")), match_info(name, infos))
            )
    return parks


async def async_parking_infos(client: DataAngersClient) -> list[ParkingInfo]:
    """Descriptions of the car parks."""
    records = await client.async_records(
        DATASET_PARKING_INFO, select=_INFO_FIELDS, limit=100
    )
    return [ParkingInfo.from_record(r) for r in records if r.get("nom")]


def parking_subentries(entry: DataAngersConfigEntry) -> dict[str, ConfigSubentry]:
    """The followed car parks of an entry."""
    return {
        subentry_id: subentry
        for subentry_id, subentry in entry.subentries.items()
        if subentry.subentry_type == SUBENTRY_DEVICE
        and subentry.data.get(CONF_KIND) == KIND_PARKING
    }


@dataclass
class ParkingData:
    """Live state of the followed car parks, by subentry id."""

    parks: dict[str, CarPark]
    updated: datetime | None


class ParkingCoordinator(DataUpdateCoordinator[ParkingData]):
    """Free spaces of the followed car parks, every 5 minutes."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} parking",
            update_interval=PARKING_INTERVAL,
        )
        self._client = client
        self.parkings = parking_subentries(entry)
        self._infos: list[ParkingInfo] = []
        self._infos_at: datetime | None = None

    async def _async_update_data(self) -> ParkingData:
        now = dt_util.utcnow()
        try:
            if self._infos_at is None or now - self._infos_at > INFO_INTERVAL:
                self._infos = await async_parking_infos(self._client)
                self._infos_at = now
            parks = await async_car_parks(self._client, self._infos)
            updated = await self._client.async_dataset_modified(DATASET_PARKING_SPACES)
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the car parks: {err}") from err
        by_name = {park.name: park for park in parks}
        return ParkingData(
            parks={
                subentry_id: by_name[subentry.data[CONF_PARKING]]
                for subentry_id, subentry in self.parkings.items()
                if subentry.data.get(CONF_PARKING) in by_name
            },
            updated=updated,
        )
