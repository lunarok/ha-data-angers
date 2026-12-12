"""Assist intents and LLM tools, on answers recorded from data.angers.fr."""

from __future__ import annotations

from datetime import datetime

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.data_angers import llm as platform
from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    DOMAIN,
    SUBENTRY_DEVICE,
)
from custom_components.data_angers.devices import parking_subentry_data
from custom_components.data_angers.intents import say_day
from homeassistant.components.llm import LLMTools
from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.llm import LLM_API_ASSIST, LLMContext
from homeassistant.util import dt as dt_util

from .conftest import RECORDED_ON, Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")


@pytest.fixture(autouse=True)
async def paris(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Angers time, on the day the fixtures were recorded."""
    await hass.config.async_set_time_zone("Europe/Paris")
    hass.config.language = "fr"
    freezer.move_to(
        datetime(
            RECORDED_ON.year,
            RECORDED_ON.month,
            RECORDED_ON.day,
            10,
            tzinfo=dt_util.get_default_time_zone(),
        )
    )


def _device(kind: str, title: str, **data) -> dict:
    return {
        "data": {"kind": kind, **data},
        "subentry_type": SUBENTRY_DEVICE,
        "title": title,
        "unique_id": kind,
    }


async def _setup(hass: HomeAssistant, *devices: dict) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        subentries_data=list(devices),
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _ask(
    hass: HomeAssistant, intent_type: str, language: str = "fr", **slots: str
) -> str:
    response = await intent.async_handle(
        hass,
        "test",
        intent_type,
        {name: {"value": value} for name, value in slots.items()},
        language=language,
    )
    return response.speech["plain"]["speech"]


def test_say_day() -> None:
    """Days are said as people say them."""
    today = RECORDED_ON
    assert say_day(today, "fr") == "aujourd'hui"
    assert say_day(today.replace(day=13), "en") == "tomorrow"
    assert say_day(today.replace(day=17), "fr") == "jeudi 17 décembre"
    assert say_day(today.replace(day=17), "en") == "Thursday December 17"


@pytest.mark.usefixtures("portal")
async def test_where_to_dispose(hass: HomeAssistant) -> None:
    """The sorting guide answers, with the closest bin of the place."""
    await _setup(hass, _device("dropoff", "Points d'apport"))
    speech = await _ask(hass, "DataAngersWhereToDispose", waste="bouteille en verre")
    assert speech.startswith(
        "Bouteille en verre (vin, jus de fruits, bière, huile) : la borne à verre."
    )
    assert "La borne la plus proche est Rue du Prieure, à " in speech
    speech = await _ask(hass, "DataAngersWhereToDispose", "en", waste="pile")
    assert speech.startswith("Pile: supermarkets or the recycling centre.")
    speech = await _ask(hass, "DataAngersWhereToDispose", waste="xyz")
    assert speech == (
        "Je ne trouve pas « xyz » dans le guide du tri d'Angers Loire Métropole."
    )


@pytest.mark.usefixtures("portal")
async def test_collections(hass: HomeAssistant) -> None:
    """Next collection of each bin, or of the bin asked for."""
    await _setup(hass, _device("waste", "Déchets", recycling_centre="nearest"))
    speech = await _ask(hass, "DataAngersNextCollection")
    assert "Prochaine collecte ordures ménagères : " in speech
    assert "Prochaine collecte tri : " in speech
    speech = await _ask(hass, "DataAngersNextCollection", waste="tri")
    assert "ordures" not in speech
    # Entity names follow the language of Home Assistant.
    speech = await _ask(hass, "DataAngersNextCollection", "en")
    assert "Prochaine collecte ordures ménagères: " in speech


async def test_parking(hass: HomeAssistant, portal: Portal) -> None:
    """Free spaces of the car parks followed, or of the one asked for."""
    await _setup(
        hass,
        parking_subentry_data("Ralliement", "Parking du Ralliement"),
        parking_subentry_data("Republique", "Parking Fleur d'Eau Les Halles"),
    )
    free = next(
        r["disponible"]
        for r in load_fixture("parking_spaces")["results"]
        if r["nom"] == "Ralliement"
    )
    speech = await _ask(hass, "DataAngersParking", name="ralliement")
    assert speech == f"Parking du Ralliement : {free} places libres."
    speech = await _ask(hass, "DataAngersParking")
    assert speech.count("places libres") == 2
    speech = await _ask(hass, "DataAngersParking", "en", name="mail")
    assert speech == 'No Car park device matches "mail".'


@pytest.mark.usefixtures("portal")
async def test_missing_devices(hass: HomeAssistant) -> None:
    """Each intent says when nothing is set up for it."""
    await _setup(hass, _device("dropoff", "Points d'apport"))
    assert await _ask(hass, "DataAngersNextDeparture") == (
        "Aucun appareil Arrêt Irigo n'est configuré dans Data Angers."
    )
    assert await _ask(hass, "DataAngersWorks", "en") == (
        "No Roadworks device is set up in Data Angers."
    )
    assert await _ask(hass, "DataAngersAirPollen") == (
        "Aucun appareil Qualité de l'air ou Pollen n'est configuré dans Data Angers."
    )


@pytest.mark.usefixtures("portal")
async def test_llm_tools(hass: HomeAssistant) -> None:
    """LLM agents get one tool per intent, named after the integration."""
    context = LLMContext(
        platform="test",
        context=None,
        language="fr",
        assistant="conversation",
        device_id=None,
    )
    assert platform.async_get_tools(hass, context, LLM_API_ASSIST) is None
    await _setup(hass, _device("dropoff", "Points d'apport"))
    tools = platform.async_get_tools(hass, context, LLM_API_ASSIST)
    assert tools is not None
    assert isinstance(tools, LLMTools)
    assert sorted(tool.name for tool in tools.tools) == [
        "data_angers__air_pollen",
        "data_angers__next_collection",
        "data_angers__next_departure",
        "data_angers__parking",
        "data_angers__where_to_dispose",
        "data_angers__works",
    ]
    assert platform.async_get_tools(hass, context, "other") is None
