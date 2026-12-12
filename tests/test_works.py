"""Roadworks: Info Travaux near the place or a zone, on recorded answers."""

from __future__ import annotations

import copy
from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    DOMAIN,
    EVENT_NEW_WORKS,
    SUBENTRY_DEVICE,
)
from custom_components.data_angers.devices import works_subentry_data
from custom_components.data_angers.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.data_angers.works import WORKS_INTERVAL
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from .conftest import Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
# Saturday noon, the day the answers were recorded.
NOW = "2026-12-12 12:00:00+01:00"
RALLIEMENT = {"name": "Ralliement", "latitude": 47.4712, "longitude": -0.5518}


@pytest.fixture(autouse=True)
async def recorded_time(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The time of the recording, and a zone at place du Ralliement."""
    freezer.move_to(NOW)
    assert await async_setup_component(
        hass, "zone", {"zone": [{**RALLIEMENT, "radius": 100}]}
    )


def _place(hass: HomeAssistant, *zones: str | None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        version=2,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        subentries_data=[
            works_subentry_data(hass, zone, zone and zone.split(".")[1], 1000)
            for zone in zones
        ],
    )


async def _setup(hass: HomeAssistant, *zones: str | None) -> MockConfigEntry:
    entry = _place(hass, *zones)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _subentry_id(entry: MockConfigEntry, zone: str | None) -> str:
    return next(
        subentry_id
        for subentry_id, subentry in entry.subentries.items()
        if subentry.data.get("centre") == zone
    )


def _state(
    hass: HomeAssistant, entry: MockConfigEntry, zone: str | None, domain: str, key: str
) -> Any:
    unique_id = f"{entry.unique_id}_works_{_subentry_id(entry, zone)}_{key}"
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)
    assert entity_id, unique_id
    state = hass.states.get(entity_id)
    assert state is not None
    return state


async def _open_step(hass: HomeAssistant, entry: MockConfigEntry) -> dict:
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_DEVICE), context={"source": "user"}
    )
    assert result["menu_options"][-1] == "works"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "works"}
    )
    assert result["step_id"] == "works"
    return result


async def test_add_works(hass: HomeAssistant, portal: Portal) -> None:
    """Works around the place, then around a zone, each once."""
    entry = await _setup(hass)
    result = await _open_step(hass, entry)
    assert result["description_placeholders"] == {"address": CAMELIAS.label}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"radius": 1000}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Roadworks"
    assert dict(subentry.data) == {"kind": "works", "radius": 1000}

    # The place is already followed; a zone must exist.
    result = await _open_step(hass, entry)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"radius": 500}
    )
    assert result["errors"] == {"centre": "works_already_followed"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"centre": "zone.nowhere", "radius": 500}
    )
    assert result["errors"] == {"centre": "invalid_zone"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"centre": "zone.ralliement", "radius": 1000}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    titles = sorted(s.title for s in entry.subentries.values())
    assert titles == ["Roadworks", "Roadworks (Ralliement)"]
    state = _state(hass, entry, "zone.ralliement", "sensor", "in_progress")
    assert state.state == "15"


async def test_works_entities(hass: HomeAssistant, portal: Portal) -> None:
    """Counts, list, traffic and calendar of each Works device."""
    entry = await _setup(hass, None, "zone.ralliement")

    # Beaucouzé is outside the City of Angers: nothing around the place.
    assert _state(hass, entry, None, "sensor", "in_progress").state == "0"
    assert _state(hass, entry, None, "sensor", "upcoming").state == "0"
    assert _state(hass, entry, None, "binary_sensor", "traffic").state == STATE_OFF

    in_progress = _state(hass, entry, "zone.ralliement", "sensor", "in_progress")
    assert in_progress.entity_id == "sensor.roadworks_ralliement_works_in_progress"
    assert in_progress.state == "15"
    assert in_progress.attributes["radius"] == 1000
    assert in_progress.attributes["latitude"] == RALLIEMENT["latitude"]
    works = in_progress.attributes["works"]
    assert len(works) == 15
    distances = [w["distance"] for w in works]
    assert distances == sorted(distances)
    assert all(w["distance"] <= 1000 for w in works)
    first = next(w for w in works if w["id"] == "105027")
    assert first["title"] == "Réaménagement intérieur, rue Saint-Jean"
    assert first["traffic"] == "slow"
    assert first["end"].startswith("2027-02-28")

    upcoming = _state(hass, entry, "zone.ralliement", "sensor", "upcoming")
    assert upcoming.state == "5"
    starts = [w["start"] for w in upcoming.attributes["works"]]
    assert starts == sorted(starts)

    traffic = _state(hass, entry, "zone.ralliement", "binary_sensor", "traffic")
    assert traffic.state == STATE_ON
    assert traffic.attributes["traffic"] == "deviated"

    calendar = _state(hass, entry, "zone.ralliement", "calendar", "calendar")
    assert calendar.state == STATE_ON
    assert calendar.attributes["message"] == "Réaménagement intérieur, rue Saint-Jean"
    events = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": calendar.entity_id,
            "start_date_time": "2026-12-14 00:00:00+01:00",
            "end_date_time": "2026-12-15 00:00:00+01:00",
        },
        blocking=True,
        return_response=True,
    )
    summaries = [e["summary"] for e in events[calendar.entity_id]["events"]]
    assert "Coulage de chape, quai Robert-Fèvre" in summaries
    assert "Pose de vitrage, rue du Mail" not in summaries

    registered = er.async_get(hass).async_get(in_progress.entity_id)
    assert registered is not None
    device = dr.async_get(hass).async_get(registered.device_id)
    assert device is not None
    assert device.name == "Roadworks (ralliement)"
    assert device.manufacturer == "Ville d'Angers"

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    followed = diagnostics["works"]["Roadworks (ralliement)"]
    assert followed["zone"] == "zone.ralliement"
    assert len(followed["works"]) == 23
    assert diagnostics["works"]["Roadworks"]["works"] == []


async def test_new_works_event(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """An event announces a work that appears, not the ones already known."""
    answer = load_fixture("works_ralliement")
    fewer = copy.deepcopy(answer)
    fewer["results"] = [r for r in fewer["results"] if r["id"] != 108475]
    portal.overrides["works_ralliement"] = fewer
    events = async_capture_events(hass, EVENT_NEW_WORKS)
    entry = await _setup(hass, "zone.ralliement")
    assert events == []

    portal.overrides.clear()
    freezer.tick(WORKS_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(events) == 1
    assert events[0].data["id"] == "108475"
    assert events[0].data["device"] == "Roadworks (ralliement)"
    assert events[0].data["config_entry_id"] == entry.entry_id
    assert events[0].data["traffic"] == "normal"


@pytest.mark.usefixtures("portal")
async def test_zone_removed(hass: HomeAssistant) -> None:
    """The entities are unavailable while the zone does not exist."""
    entry = await _setup(hass, "zone.gone")
    state = _state(hass, entry, "zone.gone", "sensor", "in_progress")
    assert state.state == STATE_UNAVAILABLE
    state = _state(hass, entry, "zone.gone", "binary_sensor", "traffic")
    assert state.state == STATE_UNAVAILABLE


@pytest.mark.usefixtures("portal")
async def test_reconfigure_works(hass: HomeAssistant) -> None:
    """The zone and the radius are changed with Reconfigure."""
    entry = await _setup(hass, None)
    subentry_id = next(iter(entry.subentries))
    result = await entry.start_subentry_reconfigure_flow(hass, subentry_id)
    assert result["step_id"] == "works"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"centre": "zone.ralliement", "radius": 1000}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    subentry = entry.subentries[subentry_id]
    assert subentry.title == "Roadworks (Ralliement)"
    assert subentry.unique_id == "works_zone.ralliement"
    assert dict(subentry.data) == {
        "kind": "works",
        "radius": 1000,
        "centre": "zone.ralliement",
    }
    # The place is free again: it can be followed by a new device.
    result = await _open_step(hass, entry)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"radius": 1000}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
