"""Drop-off points near the place, and the sorting guide ("Où jeter ?").

``point-apport-volontaire-dechets`` lists the bins of Angers Loire Métropole
in the street: one row per site, with the code of its glass, recycling,
household waste and food waste containers (the string "<null>" when there is
none). Textile bins are in ``points-dapport-volontaire-textile``.
``nomenclature-des-dechets`` tells where each kind of waste goes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import re
from typing import TYPE_CHECKING, Any
import unicodedata

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DataAngersClient, DataAngersError
from .const import (
    DATASET_DROPOFF,
    DATASET_SORTING_GUIDE,
    DATASET_TEXTILE,
    DOMAIN,
    DROPOFF_FIELDS,
    DROPOFF_TYPES,
)
from .parking import distance_m

if TYPE_CHECKING:
    from . import DataAngersConfigEntry

_LOGGER = logging.getLogger(__name__)

DROPOFF_INTERVAL = timedelta(days=1)
SORTING_GUIDE_TTL = timedelta(days=1)
# Points kept per type: the closest one is the state, the others attributes.
NEAREST_COUNT = 5
_NONE = "<null>"

# Destinations of the sorting guide, found by words in its free text, in the
# order of the text. Keys are translated in the card and the documentation.
DESTINATIONS = [
    ("recycling", r"\btri \(sac"),
    ("glass", r"conteneur verre"),
    ("biowaste", r"biod[ée]chets"),
    ("compost", r"composteur"),
    ("household", r"ordures m[ée]nag[èe]res"),
    ("recycling_centre", r"d[ée]ch[èe]terie"),
    ("shops", r"grande distribution"),
    ("associations", r"associations"),
    ("pharmacy", r"pharmacie"),
    ("optician", r"opticien"),
    ("firewood", r"bois de chauffage"),
    ("garage", r"garagiste"),
    ("specialist", r"entreprise sp[ée]cialis[ée]e"),
]
# Destination -> type of drop-off point where it can go.
DESTINATION_DROPOFF = {
    "recycling": "recycling",
    "glass": "glass",
    "biowaste": "biowaste",
    "household": "household",
}


@dataclass(frozen=True)
class DropoffPoint:
    """A drop-off site."""

    address: str
    commune: str
    latitude: float
    longitude: float
    distance: float
    code: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """As shown in the attributes and the service answer."""
        return {
            "address": self.address,
            "commune": self.commune,
            "distance": round(self.distance),
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


def _title(value: Any) -> str:
    """ "RUE DU CLON" -> "Rue du Clon"; mixed case is kept."""
    text = " ".join(str(value or "").split())
    if text != text.upper():
        return text
    words = text.lower().split(" ")
    small = {"de", "du", "des", "la", "le", "les", "d", "l", "et", "a", "aux", "au"}
    return " ".join(
        w if i and w in small else w[:1].upper() + w[1:] for i, w in enumerate(words)
    )


def _points(
    records: list[dict[str, Any]],
    geo: str,
    commune: str,
    code: str | None,
    latitude: float,
    longitude: float,
) -> list[DropoffPoint]:
    found = []
    for record in records:
        point = record.get(geo) or {}
        if "lat" not in point or "lon" not in point:
            continue
        lat, lon = float(point["lat"]), float(point["lon"])
        found.append(
            DropoffPoint(
                address=_title(record.get("adresse")),
                commune=_title(record.get(commune)),
                latitude=lat,
                longitude=lon,
                distance=distance_m(latitude, longitude, lat, lon),
                code=str(record[code]) if code and record.get(code) else None,
            )
        )
    return sorted(found, key=lambda p: p.distance)


def _geom(latitude: float, longitude: float) -> str:
    return f"geom'POINT({longitude} {latitude})'"


async def async_dropoff_points(
    client: DataAngersClient, latitude: float, longitude: float
) -> dict[str, list[DropoffPoint]]:
    """The closest drop-off points of each type."""
    point = _geom(latitude, longitude)
    result: dict[str, list[DropoffPoint]] = {}
    for kind, column in DROPOFF_FIELDS.items():
        records = await client.async_records(
            DATASET_DROPOFF,
            where=f'{column} is not null and {column} != "{_NONE}"',
            select=f"adresse,nom_commune,{column},point_geo_pav",
            order_by=f"distance(point_geo_pav, {point})",
            limit=NEAREST_COUNT,
        )
        result[kind] = _points(
            records, "point_geo_pav", "nom_commune", column, latitude, longitude
        )
    records = await client.async_records(
        DATASET_TEXTILE,
        select="adresse,nom_com,collecteur,geo_point_2d",
        order_by=f"distance(geo_point_2d, {point})",
        limit=NEAREST_COUNT,
    )
    result["textile"] = _points(
        records, "geo_point_2d", "nom_com", None, latitude, longitude
    )
    return result


class DropoffCoordinator(DataUpdateCoordinator[dict[str, list[DropoffPoint]]]):
    """The closest drop-off points of the place, once a day."""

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
            name=f"{DOMAIN} drop-off points",
            update_interval=DROPOFF_INTERVAL,
        )
        self._client = client
        self.latitude = latitude
        self.longitude = longitude

    async def _async_update_data(self) -> dict[str, list[DropoffPoint]]:
        try:
            return await async_dropoff_points(
                self._client, self.latitude, self.longitude
            )
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the drop-off points: {err}") from err


# Sorting guide --------------------------------------------------------------


def normalise(text: str) -> str:
    """Lower case, without accents nor punctuation."""
    text = unicodedata.normalize("NFKD", text.lower().replace("œ", "oe"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def destinations(text: str) -> list[str]:
    """Destination keys of the free text, in its order."""
    found = []
    for key, pattern in DESTINATIONS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            found.append((match.start(), key))
    return [key for _, key in sorted(found)]


@dataclass(frozen=True)
class SortingItem:
    """A kind of waste of the sorting guide."""

    product: str
    category: str
    destination: str
    destinations: list[str]
    future: str | None
    tip: str | None
    words: str = field(compare=False)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> SortingItem | None:
        """None for a row without a product."""
        product = " ".join(str(record.get("produits") or "").split())
        if not product:
            return None
        destination = " ".join(str(record.get("qu_est_ce_que_j_en_fais") or "").split())
        category = str(record.get("typologie_des_dechets") or "").strip()
        found = destinations(destination)
        if category.lower().startswith("textile") and "textile" not in found:
            found.append("textile")
        return cls(
            product=product,
            category=category,
            destination=destination,
            destinations=found,
            future=(str(record.get("que_va_t_il_devenir") or "").strip() or None),
            tip=(
                str(record.get("comment_eviter_de_le_produire") or "").strip() or None
            ),
            words=normalise(f"{product} {category}"),
        )

    def as_dict(self) -> dict[str, Any]:
        """As returned by the where_to_dispose action."""
        return {
            "product": self.product,
            "category": self.category,
            "destination": self.destination,
            "destinations": self.destinations,
            "future": self.future,
            "tip": self.tip,
        }


def parse_sorting_guide(records: list[dict[str, Any]]) -> list[SortingItem]:
    """The items of the guide, without the repeated rows."""
    items: list[SortingItem] = []
    seen: set[tuple[str, str]] = set()
    for record in records:
        item = SortingItem.from_record(record)
        if item is None or (item.product, item.destination) in seen:
            continue
        seen.add((item.product, item.destination))
        items.append(item)
    return items


def search(items: list[SortingItem], query: str, limit: int = 10) -> list[SortingItem]:
    """Items whose name holds every word of the query, best first."""
    words = normalise(query).split()
    if not words:
        return []
    # "bouteilles" finds "bouteille": compare without a final s or x.
    stems = [w[:-1] if len(w) > 3 and w[-1] in "sx" else w for w in words]
    phrase = " ".join(words)
    scored = []
    for item in items:
        if not all(stem in item.words for stem in stems):
            continue
        product = normalise(item.product)
        if product == phrase:
            rank = 0
        elif product.startswith(phrase):
            rank = 1
        elif product.startswith(stems[0]):
            rank = 2
        else:
            rank = 3
        score = (rank, len(product))
        scored.append((score, item.product, item))
    return [item for _, _, item in sorted(scored, key=lambda s: (s[0], s[1]))[:limit]]


@dataclass
class _Cache:
    items: list[SortingItem]
    fetched: datetime


async def async_sorting_guide(
    hass: HomeAssistant, client: DataAngersClient
) -> list[SortingItem]:
    """The sorting guide, read once a day."""
    cache: _Cache | None = hass.data.get(f"{DOMAIN}_sorting_guide")
    now = dt_util.utcnow()
    if cache and now - cache.fetched < SORTING_GUIDE_TTL:
        return cache.items
    records: list[dict[str, Any]] = []
    while True:
        page = await client.async_records(
            DATASET_SORTING_GUIDE, limit=100, offset=len(records)
        )
        records.extend(page)
        if len(page) < 100:
            break
    items = parse_sorting_guide(records)
    hass.data[f"{DOMAIN}_sorting_guide"] = _Cache(items, now)
    return items


def nearest_for(
    points: dict[str, list[DropoffPoint]] | None, item: SortingItem
) -> dict[str, Any] | None:
    """The closest drop-off point where the item can go, if any."""
    if not points:
        return None
    for key in item.destinations:
        kind = DESTINATION_DROPOFF.get(key, key if key in DROPOFF_TYPES else None)
        if kind and points.get(kind):
            return {"type": kind, **points[kind][0].as_dict()}
    return None
