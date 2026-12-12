"""Car parks: free spaces in real time, on answers recorded from data.angers.fr."""

from __future__ import annotations

import copy

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    DOMAIN,
    SUBENTRY_DEVICE,
)
from custom_components.data_angers.devices import parking_subentry_data
from custom_components.data_angers.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.data_angers.parking import (
    PARKING_INTERVAL,
    ParkingInfo,
    match_info,
)
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
INFOS = [ParkingInfo.from_record(r) for r in load_fixture("parking_info")["results"]]


def _info(name: str) -> str | None:
    found = match_info(name, INFOS)
    return found.name if found else None


def test_match_names() -> None:
    """Technical live names are matched with the public descriptions."""
    assert _info("Ralliement") == "Parking du Ralliement"
    assert _info("Saint Laud") == "Parking St Laud"
    assert _info("Saint Laud 2") == "Parking St Laud II"
    assert _info("Mitterrand Maine") == "Parking Saint-Serge Mitterrand Maine"
    assert _info("Quai") == "Parking Le Quai"
    assert _info("Maternite") == "Parking Maternité"
    # Place de la République: the car park of the Halles (alias).
    assert _info("Republique") == "Parking Fleur d'Eau Les Halles"
    # Not described, or not for sure: no description rather than a wrong one.
    assert _info("Mitterrand Rennes") is None
    assert _info("Berges De Maine") is None
    assert _info("Chateau") is None


def _free(name: str) -> int:
    return next(
        r["disponible"]
        for r in load_fixture("parking_spaces")["results"]
        if r["nom"] == name
    )


def _place(*parkings: str) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        version=2,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        subentries_data=[parking_subentry_data(name, name) for name in parkings],
    )


async def _setup(hass: HomeAssistant, *parkings: str) -> MockConfigEntry:
    entry = _place(*parkings)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _entity_id(hass: HomeAssistant, domain: str, name: str, key: str) -> str:
    unique_id = f"{CAMELIAS.unique_id}_parking_{name.lower().replace(' ', '_')}_{key}"
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)
    assert entity_id, unique_id
    return entity_id


async def test_add_parking(hass: HomeAssistant, portal: Portal) -> None:
    """Car parks are offered closest first; one is added as a device."""
    entry = await _setup(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_DEVICE), context={"source": "user"}
    )
    assert "parking" in result["menu_options"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "parking"}
    )
    assert result["step_id"] == "parking"
    assert result["description_placeholders"] == {"address": CAMELIAS.label}
    options = result["data_schema"].schema["parking"].config["options"]
    labels = [o["label"] for o in options]
    assert len(labels) == 19
    # Beaucouzé is west of Angers: the car parks there are a few km away.
    assert all(" km" in label for label in labels[:16])
    ralliement = next(o for o in options if o["value"] == "Ralliement")
    assert ralliement["label"].startswith("Parking du Ralliement · 432 spaces · ")
    # Car parks without a description come last, without a distance.
    assert labels[-3:] == ["Berges De Maine", "Chateau", "Mitterrand Rennes"]

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"parking": "Ralliement"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Parking du Ralliement"
    assert dict(subentry.data) == {"kind": "parking", "parking": "Ralliement"}
    # Reloaded with the car park; a followed one is not offered again.
    state = hass.states.get(_entity_id(hass, "sensor", "Ralliement", "free"))
    assert state is not None
    assert state.state == str(_free("Ralliement"))
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_DEVICE), context={"source": "user"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "parking"}
    )
    values = [
        o["value"] for o in result["data_schema"].schema["parking"].config["options"]
    ]
    assert "Ralliement" not in values
    assert len(values) == 18


async def test_parking_entities(hass: HomeAssistant, portal: Portal) -> None:
    """Free spaces, occupancy and full, on the car park's own device."""
    entry = await _setup(hass, "Ralliement", "Berges De Maine")
    free_id = _entity_id(hass, "sensor", "Ralliement", "free")
    free = hass.states.get(free_id)
    assert free is not None
    assert free_id == "sensor.parking_ralliement_free_spaces"
    assert free.state == str(_free("Ralliement"))
    assert free.attributes["unit_of_measurement"] == "spaces"
    assert free.attributes["capacity"] == 432
    assert free.attributes["address"] == "5 PLACE DU RALLIEMENT"
    assert free.attributes["max_height"] == 1.9
    assert free.attributes["prices"]["24h"] == 20.0
    assert free.attributes["updated"]
    occupancy = hass.states.get(_entity_id(hass, "sensor", "Ralliement", "occupancy"))
    assert occupancy is not None
    assert occupancy.state == str(round(100 * (432 - _free("Ralliement")) / 432))
    full = hass.states.get(_entity_id(hass, "binary_sensor", "Ralliement", "full"))
    assert full is not None
    assert full.state == STATE_OFF

    registered = er.async_get(hass).async_get(free_id)
    assert registered is not None
    device = dr.async_get(hass).async_get(registered.device_id)
    assert device is not None
    assert device.name == "Parking Ralliement"
    assert device.manufacturer == "ALTER"

    # Without a description: free spaces, but no occupancy.
    berges = hass.states.get(_entity_id(hass, "sensor", "Berges De Maine", "free"))
    assert berges is not None
    assert berges.state == str(_free("Berges De Maine"))
    occupancy = hass.states.get(
        _entity_id(hass, "sensor", "Berges De Maine", "occupancy")
    )
    assert occupancy is not None
    assert occupancy.state == STATE_UNAVAILABLE

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["parking"]["Ralliement"]["free"] == _free("Ralliement")


async def test_parking_full_then_gone(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """Full at 0 free spaces; unavailable when the car park leaves the feed."""
    await _setup(hass, "Ralliement")
    spaces = copy.deepcopy(load_fixture("parking_spaces"))
    for record in spaces["results"]:
        if record["nom"] == "Ralliement":
            record["disponible"] = 0
    portal.overrides["parking_spaces"] = spaces
    freezer.tick(PARKING_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    full_id = _entity_id(hass, "binary_sensor", "Ralliement", "full")
    full = hass.states.get(full_id)
    assert full is not None
    assert full.state == STATE_ON

    spaces["results"] = [r for r in spaces["results"] if r["nom"] != "Ralliement"]
    freezer.tick(PARKING_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    full = hass.states.get(full_id)
    assert full is not None
    assert full.state == STATE_UNAVAILABLE


@pytest.mark.usefixtures("portal")
async def test_parking_has_no_settings(hass: HomeAssistant) -> None:
    """Reconfigure explains that a car park has nothing to set."""
    entry = await _setup(hass, "Ralliement")
    subentry_id = next(iter(entry.subentries))
    result = await entry.start_subentry_reconfigure_flow(hass, subentry_id)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_settings"
