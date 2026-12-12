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
from homeassistant.config_entries import SOURCE_USER, ConfigSubentryData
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
    assert result["options"] == {}
    entry = result["result"]
    assert entry.unique_id == "49020_2323_2"
    assert entry.version == 2
    assert [dict(s.data) for s in entry.subentries.values()] == [
        {"kind": "waste", "recycling_centre": "nearest"}
    ]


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
    # Let the reload started by the flow end inside the test.
    await hass.async_block_till_done()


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
    assert [dict(s.data) for s in result["result"].subentries.values()] == [
        {"kind": "air", "air_index": True, "episodes": False},
        {"kind": "pollen", "pollen_species": []},
    ]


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
    # Let the reload started by the flow end inside the test.
    await hass.async_block_till_done()


# "Add device" button ---------------------------------------------------------


def _place(*kinds: str, account: bool = False) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        version=2,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={
            CONF_ADDRESS: CAMELIAS.as_dict(),
            CONF_LOCATION_SOURCE: "map",
            **(ACCOUNT if account else {}),
        },
        subentries_data=[
            ConfigSubentryData(
                data={"kind": kind},
                subentry_type="device",
                title=kind,
                unique_id=kind,
            )
            for kind in kinds
        ],
    )


async def _add(hass: HomeAssistant, entry: MockConfigEntry, kind: str) -> dict:
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "device"), context={"source": "user"}
    )
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": kind}
    )


async def test_device_menu(hass: HomeAssistant, portal: Portal) -> None:
    """One button; waste, air and pollen once per place, stops always."""
    entry = _place("waste")
    entry.add_to_hass(hass)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, "device"), context={"source": "user"}
    )
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == [
        "dropoff",
        "air",
        "pollen",
        "stop",
        "parking",
        "works",
    ]
    assert result["description_placeholders"] == {"address": CAMELIAS.label}


async def test_add_waste(hass: HomeAssistant, portal: Portal) -> None:
    """The Waste device asks for the recycling centre."""
    entry = _place()
    entry.add_to_hass(hass)
    result = await _add(hass, entry, "waste")
    assert result["step_id"] == "waste"
    centres = [
        o["value"]
        for o in result["data_schema"].schema["recycling_centre"].config["options"]
    ]
    assert centres[0] == "nearest"
    assert "Brunelleries (Bouchemaine)" in centres
    assert len(centres) == 11
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"recycling_centre": "Brunelleries (Bouchemaine)"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert subentry.unique_id == "waste"
    assert dict(subentry.data) == {
        "kind": "waste",
        "recycling_centre": "Brunelleries (Bouchemaine)",
    }


async def test_add_device_offline(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Without the portal, only the closest centre and no species are offered."""
    aioclient_mock.get(
        f"{API_BASE_URL}/decheterie-angers-loire-metropole/records", status=503
    )
    aioclient_mock.get(
        f"{API_BASE_URL}/pollinarium-sentinelle-angers/records", status=503
    )
    entry = _place(account=True)
    entry.add_to_hass(hass)
    result = await _add(hass, entry, "waste")
    selector = result["data_schema"].schema["recycling_centre"]
    assert [o["value"] for o in selector.config["options"]] == ["nearest"]
    result = await _add(hass, entry, "pollen")
    assert result["data_schema"].schema["pollen_species"].config["options"] == []


async def test_add_pollen_asks_account(hass: HomeAssistant, portal: Portal) -> None:
    """Pollen asks for the Atmo Data account once; episodes then reuse it."""
    entry = _place()
    entry.add_to_hass(hass)
    result = await _add(hass, entry, "pollen")
    species = result["data_schema"].schema["pollen_species"].config["options"]
    assert len(species) == 16
    assert {"value": "betula_pendula", "label": "Bouleau (Betula pendula)"} in species
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"pollen_species": ["betula_pendula"]}
    )
    assert result["step_id"] == "atmo_data"
    assert "inscription-api" in result["description_placeholders"]["url"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], ACCOUNT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.data[CONF_USERNAME] == "test@example.com"

    result = await _add(hass, entry, "air")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"air_index": True, "episodes": True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    kinds = {s.data["kind"]: dict(s.data) for s in entry.subentries.values()}
    assert kinds["pollen"]["pollen_species"] == ["betula_pendula"]
    assert kinds["air"] == {"kind": "air", "air_index": True, "episodes": True}


async def test_add_air_nothing(hass: HomeAssistant, portal: Portal) -> None:
    """Air quality without the index nor the episodes is refused."""
    entry = _place()
    entry.add_to_hass(hass)
    result = await _add(hass, entry, "air")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"air_index": False, "episodes": False}
    )
    assert result["errors"] == {"base": "nothing_selected"}
    # The index alone needs no account.
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"air_index": True, "episodes": False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_reconfigure_device(hass: HomeAssistant, portal: Portal) -> None:
    """The settings of a device are changed with its Reconfigure button."""
    entry = _place("waste")
    entry.add_to_hass(hass)
    subentry_id = next(iter(entry.subentries))
    result = await entry.start_subentry_reconfigure_flow(hass, subentry_id)
    assert result["step_id"] == "waste"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"recycling_centre": "Brunelleries (Bouchemaine)"}
    )
    assert result["reason"] == "reconfigure_successful"
    assert entry.subentries[subentry_id].data["recycling_centre"] == (
        "Brunelleries (Bouchemaine)"
    )
