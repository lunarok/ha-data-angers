"""Diagnostics support for Data Angers."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import DataAngersConfigEntry

TO_REDACT = {
    "number",
    "street",
    "street_id",
    "fantoir",
    "latitude",
    "longitude",
    "username",
    "password",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DataAngersConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    data = entry.runtime_data
    return {
        "entry": {
            "title": "**REDACTED**",
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "version": entry.version,
        },
        "devices": [
            {
                "type": subentry.subentry_type,
                "title": subentry.title,
                "data": dict(subentry.data),
            }
            for subentry in entry.subentries.values()
        ],
        "modules": data.modules,
        "sectors": (
            [asdict(s) for s in data.collections.data.sectors]
            if data.collections and data.collections.data
            else None
        ),
        "collections": (
            {
                category: [c.day.isoformat() for c in days[:5]]
                for category, days in data.collections.data.days.items()
            }
            if data.collections and data.collections.data
            else None
        ),
        "air_quality": (
            {
                day.isoformat(): {
                    "index": forecast.index.level,
                    **{p: i.level for p, i in forecast.pollutants.items()},
                    "updated": forecast.updated.isoformat()
                    if forecast.updated
                    else None,
                }
                for day, forecast in data.air.data.items()
            }
            if data.air and data.air.data is not None
            else None
        ),
        "pollen_index": (
            {
                day.isoformat(): {
                    "index": forecast.index.level,
                    **{t: lvl.level for t, lvl in forecast.taxa.items()},
                    "source": forecast.source,
                }
                for day, forecast in data.pollen_index.data.items()
            }
            if data.pollen_index and data.pollen_index.data is not None
            else None
        ),
        "pollution_episodes": (
            {
                day.isoformat(): {e.pollutant: e.level for e in episodes.episodes}
                for day, episodes in data.episodes.data.items()
            }
            if data.episodes and data.episodes.data is not None
            else None
        ),
        "pollen": (
            {
                "updated": data.pollen.data.updated.isoformat()
                if data.pollen.data.updated
                else None,
                "species": {
                    s.key: [s.state, s.label] for s in data.pollen.data.species
                },
            }
            if data.pollen and data.pollen.data
            else None
        ),
        "transport": _transport(data),
        "parking": _parking(data),
        "works": _works(data),
        # Number of points found per type (no position: the place is a home).
        "dropoff": (
            {kind: len(points) for kind, points in data.dropoff.data.items()}
            if data.dropoff and data.dropoff.data
            else None
        ),
        "recycling_centre": (
            data.recycling.data.centre.name
            if data.recycling and data.recycling.data
            else None
        ),
    }


def _parking(data: Any) -> dict[str, Any] | None:
    coordinator = data.parking
    if coordinator is None or coordinator.data is None:
        return None
    return {
        park.name: {
            "free": park.free,
            "matched": park.info.parking_id if park.info else None,
            "capacity": park.info.capacity if park.info else None,
        }
        for park in coordinator.data.parks.values()
    } | {"_updated": str(coordinator.data.updated)}


def _works(data: Any) -> dict[str, Any] | None:
    # No coordinates: the place is often the home.
    coordinator = data.works
    if coordinator is None or coordinator.data is None:
        return None
    result: dict[str, Any] = {}
    for subentry_id, works in coordinator.data.works.items():
        subentry = coordinator.devices[subentry_id]
        result[subentry.title] = {
            "zone": subentry.data.get("centre"),
            "radius": subentry.data.get("radius"),
            "works": None if works is None else [w.works_id for w in works],
        }
    return result


def _transport(data: Any) -> dict[str, Any] | None:
    coordinator = data.transport
    if coordinator is None:
        return None
    result: dict[str, Any] = {
        "stops": {
            subentry.title: dict(subentry.data)
            for subentry in coordinator.stops.values()
        },
        "gtfs": coordinator.gtfs_meta,
    }
    if coordinator.data is None:
        return result
    timetable = coordinator.data.timetable
    result.update(
        feed_end=timetable.feed_end.isoformat() if timetable.feed_end else None,
        realtime=coordinator.data.realtime,
        realtime_updated=(
            coordinator.data.realtime_updated.isoformat()
            if coordinator.data.realtime_updated
            else None
        ),
        departures={
            coordinator.stops[subentry_id].title: [
                {
                    "line": d.line_key,
                    "time": d.expected.isoformat(),
                    "delay": d.delay,
                    "realtime": d.realtime,
                }
                for d in stop.departures[:5]
            ]
            for subentry_id, stop in coordinator.data.stops.items()
        },
        alerts={
            coordinator.stops[subentry_id].title: [a.header for a in stop.alerts]
            for subentry_id, stop in coordinator.data.stops.items()
        },
    )
    return result
