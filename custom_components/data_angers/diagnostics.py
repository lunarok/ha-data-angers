"""Diagnostics support for Data Angers."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import DataAngersConfigEntry

TO_REDACT = {"number", "street", "street_id", "fantoir", "latitude", "longitude"}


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
        "recycling_centre": (
            data.recycling.data.centre.name
            if data.recycling and data.recycling.data
            else None
        ),
    }
