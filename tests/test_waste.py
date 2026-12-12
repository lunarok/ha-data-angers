"""Tests for the waste module, on answers recorded from data.angers.fr."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.data_angers.api import (
    Address,
    DataAngersClient,
    house_number,
    sector_serves,
)
from custom_components.data_angers.const import (
    API_BASE_URL,
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_RECYCLING_CENTRE,
    DOMAIN,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .conftest import RECORDED_ON, Portal, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
OM = "20160303164515287294"
TRI = "20160303164534287319"


def _at(hour: int, minute: int = 0, day: date = RECORDED_ON) -> datetime:
    return datetime(
        day.year,
        day.month,
        day.day,
        hour,
        minute,
        tzinfo=dt_util.get_default_time_zone(),
    )


@pytest.fixture
async def paris(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Angers time, on the day the fixtures were recorded."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(_at(10))


async def _setup(hass: HomeAssistant, **options) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: ["waste"], **options},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _entity(hass: HomeAssistant, domain: str, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        domain, DOMAIN, f"{CAMELIAS.unique_id}_{key}"
    )
    assert entity_id, key
    return entity_id


def _state(hass: HomeAssistant, domain: str, key: str):
    state = hass.states.get(_entity(hass, domain, key))
    assert state is not None
    return state


# Sector matching ---------------------------------------------------------


@pytest.mark.parametrize(
    ("number", "expected"),
    [("12", 12), ("23BIS", 23), (" 2A", 2), ("", None), ("BIS", None)],
)
def test_house_number(number: str, expected: int | None) -> None:
    """The numeric part of a house number is used."""
    assert house_number(number) == expected


@pytest.mark.parametrize(
    ("record", "number", "expected"),
    [
        ({"icote": "T", "num_debut": "0", "num_fin": "9999"}, 7, True),
        ({"icote": None, "num_debut": "0", "num_fin": "9999"}, 8, True),
        ({"icote": "P", "num_debut": "0", "num_fin": "14"}, 14, True),
        ({"icote": "P", "num_debut": "0", "num_fin": "14"}, 13, False),
        ({"icote": "P", "num_debut": "0", "num_fin": "14"}, 16, False),
        ({"icote": "I", "num_debut": "0", "num_fin": "9999"}, 13, True),
        ({"icote": "I", "num_debut": "0", "num_fin": "9999"}, 14, False),
        ({"icote": "P", "num_debut": "16", "num_fin": "20"}, None, True),
    ],
)
def test_sector_serves(record: dict, number: int | None, expected: bool) -> None:
    """icote: T both sides, P even, I odd; numbers within the range."""
    assert sector_serves(record, number) is expected


def _street(street: str, insee: str, street_id: str | None, number: str) -> Address:
    return Address(number, street, "", insee, street_id, None, 47.47, -0.55)


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        # Whole street, one sector per category.
        (
            _street("SQUARE DES CAMELIAS", "49020", "2323", "2"),
            {("OM", OM), ("TRI", TRI)},
        ),
        # Even number in a range, odd number, and a gap served by a drop-off point.
        (
            _street("RUE MARCEL PAJOTIN", "49007", "1016", "10"),
            {("OM", "20160211112526566434"), ("TRI", "20160211112546566460")},
        ),
        (
            _street("RUE MARCEL PAJOTIN", "49007", "1016", "17"),
            {("OM", "20160211112526566434"), ("TRI", "20160211112546566460")},
        ),
        (
            _street("RUE MARCEL PAJOTIN", "49007", "1016", "18"),
            {("PAV", "20160311154730092419")},
        ),
        # Two OM sectors: the regular one and one for holiday weeks.
        (
            _street("SQUARE DU MARECHAL JUIN", "49007", "747", "3"),
            {
                ("OM", "20241231142554607297"),
                ("OM", "20160211112614566486"),
                ("TRI", "20160211112654566512"),
            },
        ),
        # No id_voie in the sector dataset: matched by name in the commune.
        (
            _street("IMPASSE DES TOURNEBELLES", "49007", None, "4"),
            {
                ("OM", "20231207113629263273"),
                ("OM", "20241219095237389740"),
                ("TRI", "20231207113538263218"),
            },
        ),
    ],
)
async def test_sectors(
    hass: HomeAssistant,
    portal: Portal,
    address: Address,
    expected: set[tuple[str, str]],
) -> None:
    """The sectors serving an address, from the recorded sector dataset."""
    client = DataAngersClient(async_get_clientsession(hass))
    sectors = await client.async_sectors(address)
    assert {(s.category, s.sector_id) for s in sectors} == expected


async def test_collections_paginate(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """More than 100 collection days are fetched page by page."""
    url = f"{API_BASE_URL}/calendrier-tri-et-plus/records"
    page = [{"id_secteur": OM, "date_collecte": "2027-01-07", "exception": "N"}] * 100
    aioclient_mock.get(url, params={"offset": "100"}, json={"results": page[:5]})
    aioclient_mock.get(url, json={"results": page})
    client = DataAngersClient(async_get_clientsession(hass))

    days = await client.async_collections([OM], RECORDED_ON, date(2027, 12, 12))

    assert len(days) == 105
    assert "offset" not in aioclient_mock.mock_calls[0][1].query
    assert aioclient_mock.mock_calls[1][1].query["offset"] == "100"


# Entities ----------------------------------------------------------------


@pytest.mark.usefixtures("paris")
async def test_collection_entities(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """Next collection and today/tomorrow, Beaucouzé: OM Thursday, TRI odd Wednesday."""
    await _setup(hass)

    om = _state(hass, "sensor", "next_collection_om")
    assert om.state == "2026-12-17"
    assert om.attributes["next_dates"] == ["2026-12-17", "2026-12-24", "2026-12-31"]
    assert om.attributes["days_until"] == 5
    assert om.attributes["exception"] is False
    assert om.attributes["sectors"] == ["BEAUCOUZE - OM : JEUDI - JOURNEE"]
    assert om.attributes["device_class"] == "date"

    tri = _state(hass, "sensor", "next_collection_tri")
    assert tri.state == "2026-12-16"
    assert tri.attributes["next_dates"] == ["2026-12-16", "2026-12-30", "2027-01-13"]

    assert _state(hass, "binary_sensor", "collection_today_tri").state == "off"
    assert _state(hass, "binary_sensor", "collection_tomorrow_tri").state == "off"

    # Later days: the integration refreshes with later dates.
    portal.any_day = True
    collections = hass.config_entries.async_entries(DOMAIN)[0].runtime_data.collections
    freezer.move_to(_at(8, 0, date(2026, 12, 15)))
    collections.async_update_listeners()
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor", "collection_tomorrow_tri").state == "on"
    assert _state(hass, "binary_sensor", "collection_today_tri").state == "off"
    assert _state(hass, "sensor", "next_collection_tri").attributes["days_until"] == 1

    # Wednesday 16: today, and still the next collection until the day is over.
    freezer.move_to(_at(8, 0, date(2026, 12, 16)))
    collections.async_update_listeners()
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor", "collection_today_tri").state == "on"
    assert _state(hass, "binary_sensor", "collection_tomorrow_om").state == "on"
    assert _state(hass, "sensor", "next_collection_tri").state == "2026-12-16"


async def test_midnight(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """The states change at midnight without waiting for the next refresh."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(_at(23, 0))
    await _setup(hass)
    assert _state(hass, "sensor", "next_collection_tri").attributes["days_until"] == 4

    freezer.move_to(_at(0, 0, date(2026, 12, 13)) + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _state(hass, "sensor", "next_collection_tri").attributes["days_until"] == 3


@pytest.mark.usefixtures("paris")
async def test_holiday_shift(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """Easter week 2027: OM moves from Thursday 1 to Friday 2 April."""
    await _setup(hass)
    portal.any_day = True
    freezer.move_to(_at(8, 0, date(2027, 3, 26)))
    hass.config_entries.async_entries(DOMAIN)[
        0
    ].runtime_data.collections.async_update_listeners()
    await hass.async_block_till_done()
    om = _state(hass, "sensor", "next_collection_om")
    assert om.state == "2027-04-02"
    assert om.attributes["exception"] is True


@pytest.mark.usefixtures("paris")
async def test_calendar(hass: HomeAssistant, portal: Portal) -> None:
    """Every collection of the next 12 months is an all-day event."""
    await _setup(hass)
    entity_id = _entity(hass, "calendar", "collections")
    state = hass.states.get(entity_id)
    assert state.attributes["message"] == "Recycling"
    assert state.attributes["start_time"] == "2026-12-16 00:00:00"

    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": entity_id,
            "start_date_time": "2026-12-12T00:00:00+01:00",
            "end_date_time": "2027-12-12T00:00:00+01:00",
        },
        blocking=True,
        return_response=True,
    )
    events = result[entity_id]["events"]
    assert len(events) == 78
    assert events[:3] == [
        {
            "start": "2026-12-16",
            "end": "2026-12-17",
            "summary": "Recycling",
            "description": "BEAUCOUZE - TRI : MERCREDI SEM IMPAIRE - JOURNEE",
        },
        {
            "start": "2026-12-17",
            "end": "2026-12-18",
            "summary": "Household waste",
            "description": "BEAUCOUZE - OM : JEUDI - JOURNEE",
        },
        {
            "start": "2026-12-24",
            "end": "2026-12-25",
            "summary": "Household waste",
            "description": "BEAUCOUZE - OM : JEUDI - JOURNEE",
        },
    ]


@pytest.mark.usefixtures("paris")
async def test_calendar_french(hass: HomeAssistant, portal: Portal) -> None:
    """Event titles follow the language of Home Assistant."""
    hass.config.language = "fr"
    await _setup(hass)
    state = hass.states.get(_entity(hass, "calendar", "collections"))
    assert state.attributes["message"] == "Tri sélectif"


@pytest.mark.usefixtures("paris")
async def test_recycling_centre(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """The closest centre, open on Saturday 9-17 and closed on Sunday."""
    await _setup(hass)
    is_open = _state(hass, "binary_sensor", "recycling_centre_open")
    assert is_open.state == "on"
    assert is_open.attributes["name"] == "Sauloup (Saint-Jean-de-Linières)"
    assert is_open.attributes["today"] == ["09:00-17:00"]
    change = _state(hass, "sensor", "recycling_centre_next_change")
    assert dt_util.parse_datetime(change.state) == _at(17)

    # Saturday evening: closed until Monday 9:00, checked every minute.
    freezer.move_to(_at(17, 0))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _state(hass, "binary_sensor", "recycling_centre_open").state == "off"
    change = _state(hass, "sensor", "recycling_centre_next_change")
    assert dt_util.parse_datetime(change.state) == _at(9, 0, date(2026, 12, 14))


@pytest.mark.usefixtures("paris")
async def test_chosen_recycling_centre(hass: HomeAssistant, portal: Portal) -> None:
    """A centre chosen in the options replaces the closest one."""
    await _setup(hass, **{CONF_RECYCLING_CENTRE: "Brunelleries (Bouchemaine)"})
    state = _state(hass, "binary_sensor", "recycling_centre_open")
    assert state.attributes["name"] == "Brunelleries (Bouchemaine)"


@pytest.mark.usefixtures("paris")
async def test_portal_down(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The entry is retried later when the portal does not answer."""
    aioclient_mock.get(
        f"{API_BASE_URL}/secteurs-de-collecte-tri-et-plus/records", status=503
    )
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("paris")
async def test_module_disabled(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A disabled module sends no request and creates no entity."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: []},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert aioclient_mock.call_count == 0
    assert not er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert await hass.config_entries.async_unload(entry.entry_id)
