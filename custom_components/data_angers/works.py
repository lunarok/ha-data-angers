"""Roadworks and events of the City of Angers near a place or a zone.

``info-travaux`` lists the works and events announced by the Info Travaux
service of the City of Angers (not the other communes), with their dates,
their impact on traffic and a point. A Works device follows the ones within a
radius of the place, or of a Home Assistant zone (work, school…).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DataAngersClient, DataAngersError
from .const import (
    CONF_CENTRE,
    CONF_KIND,
    CONF_RADIUS,
    DATASET_WORKS,
    DEFAULT_WORKS_RADIUS,
    DOMAIN,
    EVENT_NEW_WORKS,
    KIND_WORKS,
    SUBENTRY_DEVICE,
    UPCOMING_WORKS_DAYS,
)
from .parking import distance_m

if TYPE_CHECKING:
    from . import DataAngersConfigEntry

_LOGGER = logging.getLogger(__name__)

WORKS_INTERVAL = timedelta(hours=1)
_FIELDS = (
    "id,title,description,address,startat,endat,traffic,istramway,type,geo_point_2d"
)
# Impact on traffic, from the least to the most annoying.
TRAFFIC_RANK = {"normal": 0, "slow": 1, "deviated": 2}


@dataclass(frozen=True)
class Works:
    """A work or an event of Info Travaux."""

    works_id: str
    title: str
    description: str | None
    address: str | None
    start: datetime | None
    end: datetime | None
    traffic: str | None
    tramway: bool
    event: bool
    latitude: float
    longitude: float
    distance: float

    def in_progress(self, now: datetime) -> bool:
        """Started and not over."""
        return (self.start is None or self.start <= now) and (
            self.end is None or now < self.end
        )

    def upcoming(self, now: datetime, days: int = UPCOMING_WORKS_DAYS) -> bool:
        """Starting within the next days."""
        return self.start is not None and now < self.start <= now + timedelta(days=days)

    def as_dict(self) -> dict[str, Any]:
        """As shown in the attributes and the event data."""
        return {
            "id": self.works_id,
            "title": self.title,
            "description": self.description,
            "address": self.address,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
            "traffic": self.traffic,
            "tramway": self.tramway,
            "event": self.event,
            "distance": round(self.distance),
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


def _datetime(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value)) if value else None
    except ValueError:
        return None


def parse_works(
    records: list[dict[str, Any]], latitude: float, longitude: float
) -> list[Works]:
    """Works with a point, closest first."""
    found = []
    for record in records:
        point = record.get("geo_point_2d") or {}
        if "lat" not in point or "lon" not in point or not record.get("title"):
            continue
        lat, lon = float(point["lat"]), float(point["lon"])
        found.append(
            Works(
                works_id=str(record.get("id") or record["title"]),
                title=str(record["title"]).strip(),
                description=(str(record.get("description") or "").strip() or None),
                address=(str(record.get("address") or "").strip() or None),
                start=_datetime(record.get("startat")),
                end=_datetime(record.get("endat")),
                traffic=record.get("traffic") or None,
                tramway=bool(record.get("istramway")),
                event=record.get("type") == "event",
                latitude=lat,
                longitude=lon,
                distance=distance_m(latitude, longitude, lat, lon),
            )
        )
    return sorted(found, key=lambda w: (w.distance, w.title))


async def async_works(
    client: DataAngersClient, latitude: float, longitude: float, radius: int
) -> list[Works]:
    """Works not over yet within a radius of a point."""
    records = await client.async_records(
        DATASET_WORKS,
        where=(
            f"endat >= now() and within_distance(geo_point_2d, "
            f"geom'POINT({longitude} {latitude})', {radius}m)"
        ),
        select=_FIELDS,
        order_by="startat",
        limit=100,
    )
    return parse_works(records, latitude, longitude)


def works_subentries(entry: DataAngersConfigEntry) -> dict[str, ConfigSubentry]:
    """The Works devices of an entry."""
    return {
        subentry_id: subentry
        for subentry_id, subentry in entry.subentries.items()
        if subentry.subentry_type == SUBENTRY_DEVICE
        and subentry.data.get(CONF_KIND) == KIND_WORKS
    }


@dataclass
class WorksData:
    """Works of each Works device, by subentry id (None: centre missing)."""

    works: dict[str, list[Works] | None]


class WorksCoordinator(DataUpdateCoordinator[WorksData]):
    """Works near the place or the chosen zones, every hour."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
        latitude: float,
        longitude: float,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} works",
            update_interval=WORKS_INTERVAL,
        )
        self._client = client
        self._place = (latitude, longitude)
        self.devices = works_subentries(entry)
        # Works already seen, per device: no event for them.
        self._seen: dict[str, set[str]] = {}

    def centre(self, subentry_id: str) -> tuple[float, float] | None:
        """Point followed by a Works device: its zone, or the place."""
        zone = self.devices[subentry_id].data.get(CONF_CENTRE)
        if not zone:
            return self._place
        state = self.hass.states.get(zone)
        if state is None or ATTR_LATITUDE not in state.attributes:
            return None
        return state.attributes[ATTR_LATITUDE], state.attributes[ATTR_LONGITUDE]

    async def _async_update_data(self) -> WorksData:
        works: dict[str, list[Works] | None] = {}
        try:
            for subentry_id, subentry in self.devices.items():
                centre = self.centre(subentry_id)
                if centre is None:
                    _LOGGER.warning(
                        "Zone %s of %s not found",
                        subentry.data.get(CONF_CENTRE),
                        subentry.title,
                    )
                    works[subentry_id] = None
                    continue
                radius = int(subentry.data.get(CONF_RADIUS, DEFAULT_WORKS_RADIUS))
                works[subentry_id] = await async_works(self._client, *centre, radius)
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the works: {err}") from err
        self._announce(works)
        return WorksData(works=works)

    def _announce(self, works: dict[str, list[Works] | None]) -> None:
        """Fire an event for each work that appeared since the last refresh."""
        for subentry_id, found in works.items():
            if found is None:
                continue
            ids = {w.works_id for w in found}
            seen = self._seen.get(subentry_id)
            self._seen[subentry_id] = ids
            if seen is None:
                continue  # First refresh: everything is already known.
            for item in found:
                if item.works_id not in seen:
                    self.hass.bus.async_fire(
                        EVENT_NEW_WORKS,
                        {
                            "config_entry_id": self.config_entry.entry_id,
                            "device": self.devices[subentry_id].title,
                            **item.as_dict(),
                        },
                    )

    def now(self) -> datetime:
        """Current time, for the entities."""
        return dt_util.utcnow()
