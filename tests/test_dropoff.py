"""Drop-off points and the sorting guide, on answers recorded from data.angers.fr."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    DOMAIN,
    KIND_DROPOFF,
    SUBENTRY_DEVICE,
)
from custom_components.data_angers.dropoff import (
    destinations,
    normalise,
    parse_sorting_guide,
    search,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
GUIDE = parse_sorting_guide(
    load_fixture("sorting_guide_1")["results"]
    + load_fixture("sorting_guide_2")["results"]
)


def _products(query: str) -> list[str]:
    return [item.product for item in search(GUIDE, query)]


def test_sorting_guide() -> None:
    """Destinations are read from the free text; search ignores accents."""
    assert len(GUIDE) == 173  # 199 rows, some repeated.
    assert destinations("composteur , tri (sac , bac , point d'apport volontaire)") == [
        "compost",
        "recycling",
    ]
    assert destinations("bornes à biodéchets , ordures ménagères") == [
        "biowaste",
        "household",
    ]
    assert normalise("Boîte à œufs") == "boite a oeufs"
    assert _products("pile") == ["Pile"]
    assert "Boîte à œufs en carton" in _products("oeufs")
    assert "Bouteille en verre (vin, jus de fruits, bière, huile)" in _products(
        "bouteilles verre"
    )
    assert _products("carton pizza") == ["Boîte à pizza vide"]
    assert _products("xyz") == []
    clothes = next(i for i in GUIDE if i.product == "Vêtement, Accessoire")
    assert clothes.destinations == ["associations", "recycling_centre", "textile"]


def _place(*kinds: str) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        version=2,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        subentries_data=[
            {
                "data": {"kind": kind},
                "subentry_type": SUBENTRY_DEVICE,
                "title": "Drop-off points",
                "unique_id": kind,
            }
            for kind in kinds
        ],
    )


async def _setup(hass: HomeAssistant, *kinds: str) -> MockConfigEntry:
    entry = _place(*kinds)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _state(hass: HomeAssistant, kind: str):
    unique_id = f"{CAMELIAS.unique_id}_dropoff_{kind}"
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, unique_id)
    assert entity_id, unique_id
    state = hass.states.get(entity_id)
    assert state is not None
    return state


async def test_add_dropoff(hass: HomeAssistant, portal: Portal) -> None:
    """Drop-off points are added once per place, without settings."""
    entry = await _setup(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_DEVICE), context={"source": "user"}
    )
    assert result["menu_options"][:2] == ["waste", "dropoff"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "dropoff"}
    )
    assert result["step_id"] == "dropoff"
    assert result["description_placeholders"] == {"address": CAMELIAS.label}
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Drop-off points"
    assert subentry.unique_id == KIND_DROPOFF
    assert _state(hass, "glass").state != "unavailable"

    # Once per place; nothing to reconfigure.
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_DEVICE), context={"source": "user"}
    )
    assert "dropoff" not in result["menu_options"]
    result = await entry.start_subentry_reconfigure_flow(hass, subentry.subentry_id)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_settings"


async def test_dropoff_entities(hass: HomeAssistant, portal: Portal) -> None:
    """Distance to the closest bin of each type, the others in attributes."""
    await _setup(hass, KIND_DROPOFF)
    glass = _state(hass, "glass")
    assert glass.entity_id == "sensor.drop_off_points_nearest_glass_bin"
    assert glass.attributes["unit_of_measurement"] == "m"
    assert glass.attributes["address"] == "Rue du Prieure"
    assert glass.attributes["commune"] == "Beaucouze"
    assert len(glass.attributes["points"]) == 5
    distances = [p["distance"] for p in glass.attributes["points"]]
    assert distances == sorted(distances)
    assert int(glass.state) == distances[0]
    assert int(glass.state) < 1000

    # Few food waste bins in Beaucouzé: the next ones are in Angers.
    biowaste = _state(hass, "biowaste")
    communes = [p["commune"] for p in biowaste.attributes["points"]]
    assert communes[0] == "Beaucouze"
    assert "Angers" in communes
    textile = _state(hass, "textile")
    assert textile.attributes["address"] == "8 Rue de la Renaissance"
    for kind in ("recycling", "household"):
        assert int(_state(hass, kind).state) > 0

    registered = er.async_get(hass).async_get(glass.entity_id)
    assert registered is not None
    device = dr.async_get(hass).async_get(registered.device_id)
    assert device is not None
    assert device.name == "Drop-off points"
    assert device.manufacturer == "Angers Loire Métropole"
    assert device.model == "Points d'apport volontaire"


async def _ask(hass: HomeAssistant, **data) -> dict:
    return await hass.services.async_call(
        DOMAIN, "where_to_dispose", data, blocking=True, return_response=True
    )


async def test_where_to_dispose(
    hass: HomeAssistant, portal: Portal, aioclient_mock: AiohttpClientMocker
) -> None:
    """The action answers from the guide, with the place's closest bin."""
    entry = await _setup(hass, KIND_DROPOFF)
    calls = aioclient_mock.call_count
    answer = await _ask(
        hass, query="bouteille en verre", config_entry_id=entry.entry_id
    )
    assert answer["query"] == "bouteille en verre"
    first = answer["items"][0]
    assert first["product"] == "Bouteille en verre (vin, jus de fruits, bière, huile)"
    assert first["destinations"] == ["glass"]
    assert first["destination"] == "tri (conteneur verre)"
    assert first["nearest"]["type"] == "glass"
    assert first["nearest"]["address"] == "Rue du Prieure"
    # The guide is read once, in two pages, then kept for the day.
    assert aioclient_mock.call_count == calls + 2

    answer = await _ask(hass, query="vêtement", config_entry_id=entry.entry_id)
    clothes = answer["items"][0]
    assert clothes["nearest"]["type"] == "textile"
    # No Waste device here: the recycling centre is not known.
    assert clothes["recycling_centre"] is None

    answer = await _ask(hass, query="bouteille", limit=2)
    assert len(answer["items"]) == 2
    assert all(item["nearest"] is None for item in answer["items"])
    assert aioclient_mock.call_count == calls + 2

    assert (await _ask(hass, query="xyz"))["items"] == []


@pytest.mark.usefixtures("portal")
async def test_where_to_dispose_unknown_place(hass: HomeAssistant) -> None:
    """A place that is not a Data Angers place is refused."""
    await _setup(hass)
    with pytest.raises(ServiceValidationError):
        await _ask(hass, query="pile", config_entry_id="nope")
