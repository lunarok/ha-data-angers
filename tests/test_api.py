"""Tests for the data.angers.fr client: request building, errors and parsing."""

from __future__ import annotations

import aiohttp
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.data_angers.api import (
    Address,
    DataAngersClient,
    DataAngersConnectionError,
)
from custom_components.data_angers.const import API_BASE_URL, USER_AGENT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .conftest import BEAUCOUZE, OUTSIDE

URL = f"{API_BASE_URL}/ref_loc_adresse/records"


async def test_nearest_address_query(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The nearest address query is bounded, sorted by distance and minimal."""
    aioclient_mock.get(URL, json={"total_count": 0, "results": []})
    client = DataAngersClient(async_get_clientsession(hass))

    assert await client.async_nearest_address(47.47, -0.55) is None

    _, url, _, headers = aioclient_mock.mock_calls[0]
    query = url.query
    assert query["limit"] == "1"
    assert query["where"] == (
        "within_distance(coordo_geo, geom'POINT(-0.55 47.47)', 100m)"
    )
    assert query["order_by"] == "distance(coordo_geo, geom'POINT(-0.55 47.47)')"
    assert "coordo_geo" in query["select"]
    assert headers["User-Agent"] == USER_AGENT


async def test_search_quotes_input(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """User input is quoted so it cannot break the query."""
    aioclient_mock.get(URL, json={"results": []})
    client = DataAngersClient(async_get_clientsession(hass))

    await client.async_search_addresses('rue "du" Mail', "12", "Angers")

    where = aioclient_mock.mock_calls[0][1].query["where"]
    assert where == (
        'search(nom_complet_voie, "rue \\"du\\" Mail") and numero_adresse = "12"'
        ' and search(nom_commune, "Angers")'
    )


@pytest.mark.parametrize(
    "kwargs", [{"status": 500}, {"exc": aiohttp.ClientError()}, {"exc": TimeoutError()}]
)
async def test_errors(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, kwargs: dict
) -> None:
    """HTTP and network errors become DataAngersConnectionError."""
    aioclient_mock.get(URL, **kwargs)
    client = DataAngersClient(async_get_clientsession(hass))
    with pytest.raises(DataAngersConnectionError):
        await client.async_nearest_address(47.47, -0.55)


# Parsing of recorded answers ------------------------------------------------


async def test_nearest_address_recorded(
    hass: HomeAssistant, portal: AiohttpClientMocker
) -> None:
    """The register returns numbers and ids as integers: they are stored as text."""
    client = DataAngersClient(async_get_clientsession(hass))

    address = await client.async_nearest_address(*BEAUCOUZE)

    assert address == Address(
        number="2",
        street="SQUARE DES CAMELIAS",
        commune="BEAUCOUZE",
        insee="49020",
        street_id="2323",
        fantoir="0005",
        latitude=47.47413785,
        longitude=-0.63732946,
    )
    assert address.unique_id == "49020_2323_2"


async def test_nearest_address_outside_recorded(
    hass: HomeAssistant, portal: AiohttpClientMocker
) -> None:
    """Nothing within 100 m outside the territory."""
    client = DataAngersClient(async_get_clientsession(hass))
    assert await client.async_nearest_address(*OUTSIDE) is None


async def test_search_recorded(
    hass: HomeAssistant, portal: AiohttpClientMocker
) -> None:
    """Accents are ignored by the search, which also matches parts of words."""
    client = DataAngersClient(async_get_clientsession(hass))

    single = await client.async_search_addresses("camélias", "2", "Beaucouzé")
    assert [a.label for a in single] == ["2 SQUARE DES CAMELIAS, BEAUCOUZE"]

    several = await client.async_search_addresses("rue du mail", "2")
    assert [a.label for a in several] == [
        "2 RUE DU GRAND MAILLET, ANGERS",
        "2 RUE MAILLE, ANGERS",
    ]

    assert await client.async_search_addresses("rue qui n'existe pas") == []
