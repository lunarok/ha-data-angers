"""Client for the Angers Loire Métropole open data portal (Opendatasoft Explore v2.1)."""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from typing import Any

import aiohttp

from .const import (
    API_BASE_URL,
    DATASET_ADDRESSES,
    MAX_ADDRESS_CANDIDATES,
    NEAREST_ADDRESS_RADIUS,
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


class DataAngersError(Exception):
    """Base error raised by the client."""


class DataAngersConnectionError(DataAngersError):
    """The portal could not be reached or answered with an error."""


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


def _str_or_none(value: Any) -> str | None:
    return None if value in (None, "") else str(value)


def _quote(value: str) -> str:
    """Quote a string literal for ODSQL."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _point(latitude: float, longitude: float) -> str:
    return f"geom'POINT({longitude} {latitude})'"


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
    ) -> list[dict[str, Any]]:
        """Return the records of a dataset matching the query."""
        params: dict[str, str] = {"limit": str(limit)}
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
