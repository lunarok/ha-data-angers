"""Tests for the Data Angers config flow, on answers recorded from data.angers.fr."""

from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.data_angers.const import (
    API_BASE_URL,
    ATMO_DATA_URL,
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    DOMAIN,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

from .conftest import BEAUCOUZE, OUTSIDE, Portal, recorded_address

pytestmark = pytest.mark.usefixtures("mock_setup_entry")

CAMELIAS = recorded_address("address_nearest_beaucouze")
MAILLE = recorded_address("address_search_several")


def _point(latitude: float, longitude: float) -> dict:
    return {"location": {"latitude": latitude, "longitude": longitude}}


async def _start(hass: HomeAssistant, choice: str) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": choice}
    )


async def _finish(hass: HomeAssistant, result: dict) -> dict:
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "modules"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_MODULES: ["waste"]}
    )


async def test_zone(hass: HomeAssistant, portal: Portal) -> None:
    """A zone is turned into the closest address of the register."""
    hass.config.latitude, hass.config.longitude = BEAUCOUZE
    assert await async_setup_component(hass, "zone", {})
    result = await _start(hass, "zone")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"zone": "zone.home"}
    )
    assert result["description_placeholders"] == {
        "address": "2 SQUARE DES CAMELIAS, BEAUCOUZE",
        "commune": "BEAUCOUZE",
    }
    result = await _finish(hass, result)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "2 SQUARE DES CAMELIAS, BEAUCOUZE"
    assert result["data"][CONF_ADDRESS] == CAMELIAS.as_dict()
    assert result["data"][CONF_LOCATION_SOURCE] == "zone"
    assert result["options"] == {CONF_MODULES: ["waste"]}
    assert result["result"].unique_id == "49020_2323_2"


async def test_map(hass: HomeAssistant, portal: Portal) -> None:
    """A point on the map is turned into the closest address."""
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    result = await _finish(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ADDRESS] == CAMELIAS.as_dict()
    assert result["data"][CONF_LOCATION_SOURCE] == "map"


async def test_outside_area(hass: HomeAssistant, portal: Portal) -> None:
    """A point outside Angers Loire Métropole is refused, then corrected."""
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*OUTSIDE)
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "map"
    assert result["errors"] == {"base": "outside_area"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    assert (await _finish(hass, result))["type"] is FlowResultType.CREATE_ENTRY


async def test_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A server error is shown on the form."""
    aioclient_mock.get(f"{API_BASE_URL}/ref_loc_adresse/records", status=503)
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_address_single_match(hass: HomeAssistant, portal: Portal) -> None:
    """A typed address with one match goes straight to confirmation."""
    result = await _start(hass, "address")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"number": " 2 ", "street": "camélias ", "commune": "Beaucouzé"},
    )
    assert result["step_id"] == "confirm"
    result = await _finish(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ADDRESS] == CAMELIAS.as_dict()
    assert result["data"][CONF_LOCATION_SOURCE] == "address"


async def test_address_several_matches(hass: HomeAssistant, portal: Portal) -> None:
    """Several matches are offered in a list."""
    result = await _start(hass, "address")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"number": "2", "street": "rue du mail"}
    )
    assert result["step_id"] == "pick"
    labels = [
        o["label"] for o in result["data_schema"].schema["candidate"].config["options"]
    ]
    assert labels == ["2 RUE DU GRAND MAILLET, ANGERS", "2 RUE MAILLE, ANGERS"]
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"candidate": "1"}
    )
    result = await _finish(hass, result)
    assert result["title"] == "2 RUE MAILLE, ANGERS"


async def test_address_not_found(hass: HomeAssistant, portal: Portal) -> None:
    """No match shows an error and keeps the form."""
    result = await _start(hass, "address")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"street": "rue qui n'existe pas"}
    )
    assert result["step_id"] == "address"
    assert result["errors"] == {"base": "address_not_found"}


async def test_already_configured(hass: HomeAssistant, portal: Portal) -> None:
    """The same address cannot be added twice."""
    MockConfigEntry(domain=DOMAIN, unique_id=CAMELIAS.unique_id).add_to_hass(hass)
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure(hass: HomeAssistant, portal: Portal) -> None:
    """Reconfiguring stores the new address."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=MAILLE.unique_id,
        title=MAILLE.label,
        data={CONF_ADDRESS: MAILLE.as_dict(), CONF_LOCATION_SOURCE: "address"},
        options={CONF_MODULES: ["waste"]},
    )
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "map"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == CAMELIAS.unique_id
    assert entry.title == CAMELIAS.label
    assert entry.data[CONF_ADDRESS] == CAMELIAS.as_dict()
    assert entry.data[CONF_LOCATION_SOURCE] == "map"


async def test_options(hass: HomeAssistant, portal: Portal) -> None:
    """Modules and the recycling centre can be changed afterwards."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: ["waste"]},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    selector = result["data_schema"].schema["recycling_centre"]
    centres = [option["value"] for option in selector.config["options"]]
    assert centres[0] == "nearest"
    assert "Brunelleries (Bouchemaine)" in centres
    assert len(centres) == 11
    species = result["data_schema"].schema["pollen_species"].config["options"]
    assert len(species) == 16
    assert {"value": "betula_pendula", "label": "Bouleau (Betula pendula)"} in species
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MODULES: ["air"],
            "recycling_centre": "Brunelleries (Bouchemaine)",
            "pollen_species": ["betula_pendula"],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        CONF_MODULES: ["air"],
        "recycling_centre": "Brunelleries (Bouchemaine)",
        "pollen_species": ["betula_pendula"],
    }


async def test_options_offline(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Without the portal, only the closest centre and no species are offered."""
    aioclient_mock.get(
        f"{API_BASE_URL}/decheterie-angers-loire-metropole/records", status=503
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/pollinarium-sentinelle-angers/records", status=503
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: ["waste"]},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    selector = result["data_schema"].schema["recycling_centre"]
    assert [o["value"] for o in selector.config["options"]] == ["nearest"]
    assert result["data_schema"].schema["pollen_species"].config["options"] == []


ACCOUNT = {CONF_USERNAME: "test@example.com", CONF_PASSWORD: "test-password"}


async def test_pollen_asks_account(
    hass: HomeAssistant, portal: Portal, aioclient_mock: AiohttpClientMocker
) -> None:
    """Enabling pollen asks for the Atmo Data account, checked by logging in."""
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_MODULES: ["air", "pollen"]}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "atmo_data"
    assert "inscription-api" in result["description_placeholders"]["url"]

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_USERNAME: " test@example.com ", CONF_PASSWORD: "test-password"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_USERNAME] == "test@example.com"
    assert result["data"][CONF_PASSWORD] == "test-password"
    assert result["options"] == {CONF_MODULES: ["air", "pollen"]}


async def test_pollen_refused_account(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    request: pytest.FixtureRequest,
) -> None:
    """A refused account shows an error and can be typed again."""
    aioclient_mock.post(f"{ATMO_DATA_URL}/login", status=401)
    request.getfixturevalue("portal")
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], _point(*BEAUCOUZE)
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_MODULES: ["pollen"]}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_options_pollen_asks_account(hass: HomeAssistant, portal: Portal) -> None:
    """Enabling pollen in the options asks for the account once."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: ["waste"]},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_MODULES: ["waste", "pollen"], "recycling_centre": "nearest"},
    )
    assert result["step_id"] == "atmo_data"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], ACCOUNT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_USERNAME] == "test@example.com"
    assert entry.options[CONF_MODULES] == ["waste", "pollen"]

    # The account is known: no second question.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_MODULES: ["pollen"], "recycling_centre": "nearest"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_reauth(hass: HomeAssistant, portal: Portal) -> None:
    """The Atmo Data account can be typed again."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        data={
            CONF_ADDRESS: CAMELIAS.as_dict(),
            CONF_LOCATION_SOURCE: "map",
            CONF_USERNAME: "old@example.com",
            CONF_PASSWORD: "old",
        },
        options={CONF_MODULES: ["pollen"]},
    )
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], ACCOUNT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_USERNAME] == "test@example.com"
    assert entry.data[CONF_PASSWORD] == "test-password"
