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
            "options": dict(entry.options),
        },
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
        "recycling_centre": (
            data.recycling.data.centre.name
            if data.recycling and data.recycling.data
            else None
        ),
    }
