"""Client for the Angers Loire Métropole open data portal (Opendatasoft Explore v2.1)."""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
import re
import time as monotonic_time
from typing import Any
import unicodedata

import aiohttp

from .const import (
    AIR_LABELS,
    AIR_LEVELS,
    API_BASE_URL,
    ATMO_DATA_URL,
    ATMO_TOKEN_LIFETIME,
    DATASET_ADDRESSES,
    DATASET_AIR_QUALITY,
    DATASET_CALENDAR,
    DATASET_IRIGO_FEEDS,
    DATASET_POLLINARIUM,
    DATASET_RECYCLING_CENTRES,
    DATASET_RECYCLING_HOURS,
    DATASET_SECTORS,
    EPISODE_LEVELS,
    EPISODE_POLLUTANTS,
    FEED_GTFS,
    IRIGO_FEED_WORDS,
    IRIGO_FEEDS,
    MAX_ADDRESS_CANDIDATES,
    NEAREST_ADDRESS_RADIUS,
    POLLEN_LEVELS,
    POLLEN_RESPONSIBLE,
    POLLEN_TAXA,
    POLLUTANTS,
    REQUEST_TIMEOUT,
    USER_AGENT,
)

# Fields of ref_loc_adresse used by the integration (keep the selection minimal).
_ADDRESS_FIELDS = (
    "numero_adresse",
    "nom_complet_voie",
    "nom_commune",
    "code_insee_commune",
    "id_voie_sig",
    "id_voie_fantoir",
    "coordo_geo",
)
_SECTOR_FIELDS = (
    "typvoie,libvoie,cat_secteur,id_secteur,icote,num_debut,num_fin,libsecteur"
)
# Air quality dataset: label, value and colour fields of each pollutant. The
# ozone label field is spelt with a zero ("03") in the dataset.
_POLLUTANT_FIELDS = {
    pollutant: (
        "sous_indice_03" if pollutant == "o3" else f"sous_indice_{pollutant}",
        f"sous_indice_{pollutant}_valeur",
        f"sous_indice_{pollutant}_couleur",
    )
    for pollutant in POLLUTANTS
}
_AIR_FIELDS = ",".join(
    ["date", "indice", "valeur", "couleur", "date_modif"]
    + [field for fields in _POLLUTANT_FIELDS.values() for field in fields]
)
_POLLEN_FIELDS = "name,latin_name,group,state,value"
_POLLEN_INDEX_FIELDS = ",".join(
    [
        "date_ech",
        "date_maj",
        "code_zone",
        "code_qual",
        "pollen_resp",
        "alerte",
        "source",
    ]
    + [
        f"{kind}_{suffix}"
        for suffix in POLLEN_TAXA.values()
        for kind in ("code", "conc")
    ]
)
# The portal returns at most 100 records per page.
_PAGE_SIZE = 100


class DataAngersError(Exception):
    """Base error raised by the client."""


class DataAngersConnectionError(DataAngersError):
    """The portal could not be reached or answered with an error."""


class AtmoDataAuthError(DataAngersError):
    """Atmo Data refused the account (wrong username or password)."""


@dataclass(frozen=True, slots=True)
class Address:
    """An address of the Angers Loire Métropole address register."""

    number: str
    street: str
    commune: str
    insee: str
    street_id: str | None
    fantoir: str | None
    latitude: float
    longitude: float

    @property
    def label(self) -> str:
        """Human readable label, e.g. "12 Rue X, Angers"."""
        prefix = f"{self.number} " if self.number else ""
        return f"{prefix}{self.street}, {self.commune}"

    @property
    def unique_id(self) -> str:
        """Stable identifier of the address."""
        street = self.street_id or self.fantoir or self.street.casefold()
        return f"{self.insee}_{street}_{self.number}".replace(" ", "_")

    def as_dict(self) -> dict[str, Any]:
        """Serialise for storage in a config entry."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Address:
        """Load from a config entry."""
        return cls(**data)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> Address:
        """Build from a ref_loc_adresse record."""
        geo = record.get("coordo_geo") or {}
        number = record.get("numero_adresse")
        return cls(
            number="" if number is None else str(number),
            street=str(record.get("nom_complet_voie") or ""),
            commune=str(record.get("nom_commune") or ""),
            insee=str(record.get("code_insee_commune") or ""),
            street_id=_str_or_none(record.get("id_voie_sig")),
            fantoir=_str_or_none(record.get("id_voie_fantoir")),
            latitude=float(geo.get("lat", 0.0)),
            longitude=float(geo.get("lon", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class Sector:
    """A collection sector serving an address, for one waste category."""

    category: str
    sector_id: str
    label: str


@dataclass(frozen=True, slots=True)
class Collection:
    """One collection day of a sector."""

    sector_id: str
    day: date
    exception: bool


@dataclass(frozen=True, slots=True)
class RecyclingCentre:
    """A recycling centre (déchèterie)."""

    centre_id: str
    name: str
    address: str
    phone: str | None
    latitude: float
    longitude: float


@dataclass(frozen=True, slots=True)
class OpeningSlot:
    """A slot during which a recycling centre is open (local time)."""

    day: date
    start: time
    end: time


@dataclass(frozen=True, slots=True)
class AirIndex:
    """An air quality index or sub-index.

    level is a key of AIR_LEVELS ("good"...), None when unavailable.
    """

    level: str | None
    value: int | None
    color: str | None


@dataclass(frozen=True, slots=True)
class AirForecast:
    """The air quality index of a commune for one day.

    updated is the publication time of the dataset when the portal gives it,
    else the day of the record's last change (date_modif has no time).
    """

    day: date
    index: AirIndex
    pollutants: dict[str, AirIndex]
    updated: datetime | date | None


@dataclass(frozen=True, slots=True)
class PollenSpecies:
    """A species of the pollinarium sentinelle of Angers.

    state is 0 when the species emits no pollen; label is the French text of
    the dataset ("pas d'émission"...).
    """

    name: str
    latin_name: str
    group: str
    state: int
    label: str

    @property
    def key(self) -> str:
        """Stable identifier, from the latin name ("betula_pendula")."""
        return slugify(self.latin_name or self.name)

    @property
    def emitting(self) -> bool:
        """Whether the species is emitting pollen."""
        return self.state > 0


@dataclass(frozen=True, slots=True)
class PollenLevel:
    """Level of the pollen index or of one taxon.

    level is a key of POLLEN_LEVELS ("very_low"...), None when unavailable;
    concentration is in grains/m³ (taxa only).
    """

    level: str | None
    value: int | None
    concentration: float | None = None


@dataclass(frozen=True, slots=True)
class PollenForecast:
    """The pollen index of a commune for one day (Atmo France)."""

    day: date
    index: PollenLevel
    taxa: dict[str, PollenLevel]
    responsible: list[str]
    alert: bool
    source: str | None
    updated: datetime | None


@dataclass(frozen=True, slots=True)
class PollutionEpisode:
    """The prefectoral procedure for one pollutant, one day, in a department.

    level is a value of EPISODE_LEVELS ("none", "information"...), None when
    the state is unknown; pollutant is a key of POLLUTANTS when known, else
    the label of the AASQA.
    """

    day: date
    pollutant: str
    level: str | None
    zone: str | None
    updated: datetime | None


def parse_episodes(payload: Any) -> list[PollutionEpisode]:
    """Pollution episodes of a GeoJSON answer of Atmo Data."""
    if not isinstance(payload, dict):
        raise DataAngersError("Unexpected pollution episodes answer")
    episodes = []
    for feature in payload.get("features") or []:
        props = feature.get("properties") or {}
        try:
            day = _parse_date(props["date_ech"])
        except (KeyError, TypeError, ValueError):
            continue
        label = str(props.get("lib_pol") or "")
        state = str(props.get("etat") or "").strip().upper()
        episodes.append(
            PollutionEpisode(
                day=day,
                pollutant=EPISODE_POLLUTANTS.get(slugify(label), label),
                level=EPISODE_LEVELS.get(state),
                zone=_str_or_none(props.get("lib_zone")),
                updated=_parse_datetime(props.get("date_maj")),
            )
        )
    return sorted(episodes, key=lambda e: (e.day, e.pollutant))


def _parse_datetime(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def pollen_level(value: Any, concentration: Any = None) -> PollenLevel:
    """Build a pollen level from the code_* and conc_* fields."""
    try:
        number: int | None = int(value)
    except (TypeError, ValueError):
        number = None
    level = POLLEN_LEVELS.get(number) if number is not None else None
    try:
        conc = float(concentration) if concentration is not None else None
    except (TypeError, ValueError):
        conc = None
    return PollenLevel(level=level, value=number if level else None, concentration=conc)


def slugify(text: str) -> str:
    """ASCII lower-case identifier: "Ray-grass" -> "ray_grass"."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_text.casefold()).strip("_")


def air_index(label: Any, value: Any, color: Any) -> AirIndex:
    """Build an index from the label, value and colour fields of the dataset.

    The numeric value decides the level; the label is only used when the value
    is missing. 0 (unavailable) and unknown values give no level.
    """
    try:
        number: int | None = int(value)
    except (TypeError, ValueError):
        number = None
    level = AIR_LEVELS.get(number) if number is not None else None
    if level is None and number is None and label:
        level = AIR_LABELS.get(slugify(str(label)).replace("_", " "))
    return AirIndex(
        level=level,
        value=number if level else None,
        color=_str_or_none(color) if level else None,
    )


def parse_bool(value: Any) -> bool:
    """A flag of an API: true/false, "true"/"false", "oui"/"non", 1/0."""
    if isinstance(value, str):
        return value.strip().casefold() in ("true", "1", "oui", "yes", "vrai")
    if isinstance(value, (int, float)):
        return value != 0
    return value is True


def _str_or_none(value: Any) -> str | None:
    return None if value in (None, "") else str(value)


def _quote(value: str) -> str:
    """Quote a string literal for ODSQL."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _point(latitude: float, longitude: float) -> str:
    return f"geom'POINT({longitude} {latitude})'"


def _date(value: date) -> str:
    return f"date'{value.isoformat()}'"


def _parse_date(value: Any) -> date:
    return date.fromisoformat(str(value)[:10])


def _parse_time(value: Any) -> time:
    return time.fromisoformat(str(value))


def house_number(number: str) -> int | None:
    """The numeric part of a house number ("12BIS" -> 12), None without one."""
    match = re.match(r"\s*(\d+)", number or "")
    return int(match.group(1)) if match else None


def sector_serves(record: dict[str, Any], number: int | None) -> bool:
    """Whether a row of the sector dataset covers a house number.

    icote is T (both sides, also when empty), P (even) or I (odd); num_debut
    and num_fin bound the numbers. Without a number, every row of the street
    is kept.
    """
    if number is None:
        return True
    side = (record.get("icote") or "T").upper()
    if side == "P" and number % 2:
        return False
    if side == "I" and not number % 2:
        return False
    try:
        first = int(record.get("num_debut") or 0)
        last = int(record.get("num_fin") or 9999)
    except ValueError:
        return True
    return first <= number <= last


class DataAngersClient:
    """Minimal asynchronous client for data.angers.fr."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Initialise the client with Home Assistant's shared session."""
        self._session = session

    async def async_records(
        self,
        dataset: str,
        *,
        where: str | None = None,
        select: str | None = None,
        order_by: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Return the records of a dataset matching the query."""
        params: dict[str, str] = {"limit": str(limit)}
        if offset:
            params["offset"] = str(offset)
        if where:
            params["where"] = where
        if select:
            params["select"] = select
        if order_by:
            params["order_by"] = order_by
        url = f"{API_BASE_URL}/{dataset}/records"
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await self._session.get(
                    url, params=params, headers={"User-Agent": USER_AGENT}
                )
                response.raise_for_status()
                payload = await response.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise DataAngersConnectionError(
                f"Error querying dataset {dataset}: {err}"
            ) from err
        if not isinstance(payload, dict):
            raise DataAngersError(f"Unexpected answer for dataset {dataset}")
        return list(payload.get("results") or [])

    async def async_nearest_address(
        self,
        latitude: float,
        longitude: float,
        radius: int = NEAREST_ADDRESS_RADIUS,
    ) -> Address | None:
        """Return the address closest to a point, or None outside the territory."""
        point = _point(latitude, longitude)
        records = await self.async_records(
            DATASET_ADDRESSES,
            where=f"within_distance(coordo_geo, {point}, {radius}m)",
            select=",".join(_ADDRESS_FIELDS),
            order_by=f"distance(coordo_geo, {point})",
            limit=1,
        )
        return Address.from_record(records[0]) if records else None

    async def async_search_addresses(
        self,
        street: str,
        number: str | None = None,
        commune: str | None = None,
    ) -> list[Address]:
        """Search the address register by street, number and commune."""
        clauses = [f"search(nom_complet_voie, {_quote(street)})"]
        if number:
            clauses.append(f"numero_adresse = {_quote(number)}")
        if commune:
            clauses.append(f"search(nom_commune, {_quote(commune)})")
        records = await self.async_records(
            DATASET_ADDRESSES,
            where=" and ".join(clauses),
            select=",".join(_ADDRESS_FIELDS),
            order_by="nom_commune, nom_complet_voie, numero_adresse",
            limit=MAX_ADDRESS_CANDIDATES,
        )
        return [Address.from_record(record) for record in records]

    async def _async_all_records(
        self, dataset: str, *, where: str, select: str, order_by: str
    ) -> list[dict[str, Any]]:
        """Return every matching record, one page of 100 after the other."""
        records: list[dict[str, Any]] = []
        while True:
            page = await self.async_records(
                dataset,
                where=where,
                select=select,
                order_by=order_by,
                limit=_PAGE_SIZE,
                offset=len(records),
            )
            records.extend(page)
            if len(page) < _PAGE_SIZE:
                return records

    async def async_sectors(self, address: Address) -> list[Sector]:
        """Return the collection sectors serving an address.

        The sector dataset links streets by id_voie, which is the register's
        id_voie_sig. Some streets have no id_voie: they are matched on their
        full name within the commune. A category can have several sectors
        (e.g. a separate one for holiday weeks).
        """
        if address.street_id:
            where = (
                f"id_voie = {_quote(address.street_id)}"
                f" and codinsee = {_quote(address.insee)}"
            )
        else:
            words = address.street.split()
            names = ", ".join(_quote(" ".join(words[i:])) for i in range(1, len(words)))
            if not names:
                return []
            where = (
                f"codinsee = {_quote(address.insee)} and id_voie is null"
                f" and libvoie in ({names})"
            )
        records = await self.async_records(
            DATASET_SECTORS, where=where, select=_SECTOR_FIELDS, limit=_PAGE_SIZE
        )
        number = house_number(address.number)
        street = address.street.casefold()
        sectors: dict[str, Sector] = {}
        for record in records:
            if not address.street_id and (
                f"{record.get('typvoie') or ''} {record.get('libvoie') or ''}".strip().casefold()
                != street
            ):
                continue
            if not record.get("id_secteur") or not sector_serves(record, number):
                continue
            sector = Sector(
                category=str(record.get("cat_secteur") or "").upper(),
                sector_id=str(record["id_secteur"]),
                label=str(record.get("libsecteur") or ""),
            )
            sectors.setdefault(sector.sector_id, sector)
        return list(sectors.values())

    async def async_collections(
        self, sector_ids: list[str], start: date, end: date
    ) -> list[Collection]:
        """Return the collection days of sectors, from start (included) to end."""
        if not sector_ids:
            return []
        ids = ", ".join(_quote(sector_id) for sector_id in sorted(sector_ids))
        records = await self._async_all_records(
            DATASET_CALENDAR,
            where=(
                f"id_secteur in ({ids}) and date_collecte >= {_date(start)}"
                f" and date_collecte < {_date(end)}"
            ),
            select="id_secteur,date_collecte,exception",
            order_by="date_collecte",
        )
        return [
            Collection(
                sector_id=str(record["id_secteur"]),
                day=_parse_date(record["date_collecte"]),
                exception=str(record.get("exception") or "").upper() == "O",
            )
            for record in records
            if record.get("id_secteur") and record.get("date_collecte")
        ]

    async def async_recycling_centres(self) -> list[RecyclingCentre]:
        """Return the recycling centres of the territory."""
        records = await self.async_records(
            DATASET_RECYCLING_CENTRES,
            select=(
                "id_decheterie,nom_decheterie,adresse_decheterie,"
                "telephone_decheterie,point_geo"
            ),
            limit=_PAGE_SIZE,
        )
        centres = []
        for record in records:
            geo = record.get("point_geo") or {}
            if not record.get("nom_decheterie") or "lat" not in geo:
                continue
            centres.append(
                RecyclingCentre(
                    centre_id=str(
                        record.get("id_decheterie") or record["nom_decheterie"]
                    ),
                    name=str(record["nom_decheterie"]),
                    address=str(record.get("adresse_decheterie") or ""),
                    phone=_str_or_none(record.get("telephone_decheterie")),
                    latitude=float(geo["lat"]),
                    longitude=float(geo["lon"]),
                )
            )
        return centres

    async def async_opening_slots(
        self, centre: str, start: date, end: date
    ) -> list[OpeningSlot]:
        """Return the opening slots of a recycling centre, by name.

        The hours dataset has one row per day and slot; a day without an open
        row is closed.
        """
        records = await self._async_all_records(
            DATASET_RECYCLING_HOURS,
            where=(
                f"nom_equipement = {_quote(centre)}"
                f" and jour >= {_date(start)} and jour < {_date(end)}"
            ),
            select=(
                "jour,ouvert_on,heure_debut_ouverture,heure_fin_ouverture,"
                "nom_equipement"
            ),
            order_by="jour, heure_debut_ouverture",
        )
        slots = []
        for record in records:
            if str(record.get("ouvert_on") or "").upper() != "O":
                continue
            try:
                slots.append(
                    OpeningSlot(
                        day=_parse_date(record["jour"]),
                        start=_parse_time(record["heure_debut_ouverture"]),
                        end=_parse_time(record["heure_fin_ouverture"]),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue
        return slots

    async def async_air_quality(self, insee: str, start: date) -> list[AirForecast]:
        """Return the air quality index of a commune from start on.

        The dataset holds the consolidated days and the forecasts of today
        and tomorrow, one row per commune and day.
        """
        try:
            code = str(int(insee))
        except ValueError as err:
            raise DataAngersError(f"Invalid INSEE code: {insee}") from err
        records = await self.async_records(
            DATASET_AIR_QUALITY,
            where=f"code_insee_commune = {code} and date >= {_date(start)}",
            select=_AIR_FIELDS,
            order_by="date",
            limit=10,
        )
        forecasts = []
        for record in records:
            try:
                day = _parse_date(record["date"])
            except (KeyError, TypeError, ValueError):
                continue
            updated = record.get("date_modif")
            forecasts.append(
                AirForecast(
                    day=day,
                    index=air_index(
                        record.get("indice"),
                        record.get("valeur"),
                        record.get("couleur"),
                    ),
                    pollutants={
                        pollutant: air_index(*(record.get(f) for f in fields))
                        for pollutant, fields in _POLLUTANT_FIELDS.items()
                    },
                    updated=_parse_date(updated) if updated else None,
                )
            )
        return forecasts

    async def async_pollinarium(self) -> list[PollenSpecies]:
        """Return the species of the pollinarium sentinelle and their state."""
        records = await self.async_records(
            DATASET_POLLINARIUM,
            select=_POLLEN_FIELDS,
            order_by="name",
            limit=_PAGE_SIZE,
        )
        species = []
        for record in records:
            if not record.get("name"):
                continue
            try:
                state = int(record.get("state") or 0)
            except (TypeError, ValueError):
                state = 0
            species.append(
                PollenSpecies(
                    name=str(record["name"]),
                    latin_name=str(record.get("latin_name") or ""),
                    group=str(record.get("group") or ""),
                    state=state,
                    label=str(record.get("value") or ""),
                )
            )
        return species

    async def async_dataset_modified(self, dataset: str) -> datetime | None:
        """When the data of a dataset last changed (metadata of the portal)."""
        url = f"{API_BASE_URL}/{dataset}"
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await self._session.get(
                    url, headers={"User-Agent": USER_AGENT}
                )
                response.raise_for_status()
                payload = await response.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise DataAngersConnectionError(
                f"Error reading dataset {dataset}: {err}"
            ) from err
        try:
            modified = payload["metas"]["default"]["modified"]
            return datetime.fromisoformat(modified)
        except (KeyError, TypeError, ValueError):
            return None

    async def async_irigo_feeds(self) -> dict[str, str]:
        """Addresses of the Irigo feeds, as listed by the portal.

        A feed missing from the dataset keeps its known address.
        """
        records = await self.async_records(
            DATASET_IRIGO_FEEDS, select="description,url", limit=20
        )
        return irigo_feeds(records)

    async def async_download(
        self,
        url: str,
        *,
        timeout: int = REQUEST_TIMEOUT,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes, dict[str, str]]:
        """GET a file: status, body (empty on 304) and response headers."""
        try:
            async with asyncio.timeout(timeout):
                response = await self._session.get(
                    url, headers={"User-Agent": USER_AGENT, **(headers or {})}
                )
                if response.status == 304:
                    return 304, b"", dict(response.headers)
                response.raise_for_status()
                return response.status, await response.read(), dict(response.headers)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise DataAngersConnectionError(f"Error downloading {url}: {err}") from err


def irigo_feeds(records: list[dict[str, Any]]) -> dict[str, str]:
    """Feed addresses from the records of the Irigo dataset."""
    feeds = dict(IRIGO_FEEDS)
    for record in records:
        description = " ".join(str(record.get("description") or "").casefold().split())
        url = str(record.get("url") or "").strip()
        if not url.startswith("https://"):
            continue
        for feed, words in IRIGO_FEED_WORDS.items():
            if words in description:
                feeds[feed] = url
                break
        else:
            if url.endswith(".zip"):
                feeds[FEED_GTFS] = url
    return feeds


def parse_pollen_index(payload: Any) -> list[PollenForecast]:
    """Pollen forecasts of a GeoJSON answer of Atmo Data, by day."""
    if not isinstance(payload, dict):
        raise DataAngersError("Unexpected pollen index answer")
    forecasts = []
    for feature in payload.get("features") or []:
        props = feature.get("properties") or {}
        try:
            day = _parse_date(props["date_ech"])
        except (KeyError, TypeError, ValueError):
            continue
        updated = _parse_datetime(props["date_maj"]) if "date_maj" in props else None
        forecasts.append(
            PollenForecast(
                day=day,
                index=pollen_level(props.get("code_qual")),
                taxa={
                    taxon: pollen_level(
                        props.get(f"code_{suffix}"), props.get(f"conc_{suffix}")
                    )
                    for taxon, suffix in POLLEN_TAXA.items()
                },
                responsible=[
                    POLLEN_RESPONSIBLE[name]
                    for name in str(props.get("pollen_resp") or "").split()
                    if name in POLLEN_RESPONSIBLE
                ],
                alert=parse_bool(props.get("alerte")),
                source=_str_or_none(props.get("source")),
                updated=updated,
            )
        )
    return sorted(forecasts, key=lambda f: f.day)


class AtmoDataClient:
    """Client for Atmo Data, the API of Atmo France (account needed).

    A token is requested with the username and password of the account, and
    reused for a day.
    """

    def __init__(
        self, session: aiohttp.ClientSession, username: str, password: str
    ) -> None:
        """Initialise the client with Home Assistant's shared session."""
        self._session = session
        self._username = username
        self._password = password
        self._token: str | None = None
        self._expires = 0.0

    async def async_login(self) -> None:
        """Get a new token; AtmoDataAuthError if the account is refused."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                response = await self._session.post(
                    f"{ATMO_DATA_URL}/login",
                    json={"username": self._username, "password": self._password},
                    headers={"User-Agent": USER_AGENT},
                )
                if response.status in (400, 401, 403):
                    raise AtmoDataAuthError("Atmo Data refused the account")
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise DataAngersConnectionError(
                f"Error logging in to Atmo Data: {err}"
            ) from err
        except ValueError as err:
            raise DataAngersError(f"Unexpected Atmo Data answer: {err}") from err
        token = payload.get("token") if isinstance(payload, dict) else None
        if not token:
            raise AtmoDataAuthError("Atmo Data returned no token")
        self._token = str(token)
        self._expires = monotonic_time.monotonic() + ATMO_TOKEN_LIFETIME

    async def _async_get(self, path: str, params: dict[str, str]) -> Any:
        """GET a route of the API, logging in again once if the token expired."""
        for attempt in range(2):
            if self._token is None or monotonic_time.monotonic() >= self._expires:
                await self.async_login()
            try:
                async with asyncio.timeout(REQUEST_TIMEOUT):
                    response = await self._session.get(
                        f"{ATMO_DATA_URL}{path}",
                        params=params,
                        headers={
                            "User-Agent": USER_AGENT,
                            "Authorization": f"Bearer {self._token}",
                        },
                    )
                    if response.status == 401 and attempt == 0:
                        self._token = None
                        continue
                    if response.status in (401, 403):
                        raise AtmoDataAuthError("Atmo Data refused the token")
                    response.raise_for_status()
                    return await response.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError) as err:
                raise DataAngersConnectionError(
                    f"Error querying Atmo Data {path}: {err}"
                ) from err
            except ValueError as err:
                raise DataAngersError(f"Unexpected Atmo Data answer: {err}") from err
        raise AtmoDataAuthError("Atmo Data refused the token")

    async def async_pollen_index(self, insee: str, start: date) -> list[PollenForecast]:
        """Pollen index of a commune, from start to the day after tomorrow.

        date and date_historique bound the forecast days (date_ech).
        """
        try:
            code = f"{int(insee):05d}"
        except ValueError as err:
            raise DataAngersError(f"Invalid INSEE code: {insee}") from err
        payload = await self._async_get(
            "/v2/data/indices/pollens",
            {
                "format": "geojson",
                "code_zone": code,
                "date_historique": start.isoformat(),
                "date": (start + timedelta(days=2)).isoformat(),
                "with_geom": "false",
            },
        )
        return parse_pollen_index(payload)

    async def async_episodes(self, department: str) -> list[PollutionEpisode]:
        """Pollution episodes of a department: yesterday, today and tomorrow."""
        payload = await self._async_get(
            "/v2/data/episodes/3jours",
            {"format": "geojson", "code_zone": department},
        )
        return parse_episodes(payload)
