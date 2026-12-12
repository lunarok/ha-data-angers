"""Tests for the Data Angers config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.data_angers.api import DataAngersConnectionError
from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    DOMAIN,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

from .conftest import ADDRESS, OTHER_ADDRESS

pytestmark = pytest.mark.usefixtures("mock_setup_entry")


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


async def test_zone(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """A zone is turned into the closest address."""
    assert await async_setup_component(hass, "zone", {})
    result = await _start(hass, "zone")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"zone": "zone.home"}
    )
    assert result["description_placeholders"]["address"] == ADDRESS.label
    result = await _finish(hass, result)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "1 Rue de Test, Angers"
    assert result["data"][CONF_ADDRESS] == ADDRESS.as_dict()
    assert result["data"][CONF_LOCATION_SOURCE] == "zone"
    assert result["options"] == {CONF_MODULES: ["waste"]}
    assert result["result"].unique_id == ADDRESS.unique_id
    mock_client.async_nearest_address.assert_awaited_once_with(
        hass.config.latitude, hass.config.longitude
    )


async def test_map(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """A point on the map is turned into the closest address."""
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 47.47, "longitude": -0.55}}
    )
    result = await _finish(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_LOCATION_SOURCE] == "map"


async def test_outside_area(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """A point outside Angers Loire Métropole is refused, then corrected."""
    mock_client.async_nearest_address.return_value = None
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 48.85, "longitude": 2.35}}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "map"
    assert result["errors"] == {"base": "outside_area"}

    mock_client.async_nearest_address.return_value = ADDRESS
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 47.47, "longitude": -0.55}}
    )
    assert (await _finish(hass, result))["type"] is FlowResultType.CREATE_ENTRY


async def test_cannot_connect(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """A network error is shown on the form."""
    mock_client.async_nearest_address.side_effect = DataAngersConnectionError
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 47.47, "longitude": -0.55}}
    )
    assert result["errors"] == {"base": "cannot_connect"}


async def test_address_single_match(
    hass: HomeAssistant, mock_client: AsyncMock
) -> None:
    """A typed address with one match goes straight to confirmation."""
    result = await _start(hass, "address")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"number": " 1 ", "street": "rue de test"}
    )
    mock_client.async_search_addresses.assert_awaited_once_with(
        "rue de test", "1", None
    )
    result = await _finish(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_LOCATION_SOURCE] == "address"


async def test_address_several_matches(
    hass: HomeAssistant, mock_client: AsyncMock
) -> None:
    """Several matches are offered in a list."""
    mock_client.async_search_addresses.return_value = [ADDRESS, OTHER_ADDRESS]
    result = await _start(hass, "address")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"number": "1", "street": "rue de test"}
    )
    assert result["step_id"] == "pick"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"candidate": "1"}
    )
    result = await _finish(hass, result)
    assert result["title"] == "1 Rue de Test, Avrillé"


async def test_address_not_found(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """No match shows an error and keeps the form."""
    mock_client.async_search_addresses.return_value = []
    result = await _start(hass, "address")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"street": "rue inconnue"}
    )
    assert result["step_id"] == "address"
    assert result["errors"] == {"base": "address_not_found"}


async def test_already_configured(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """The same address cannot be added twice."""
    MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS.unique_id).add_to_hass(hass)
    result = await _start(hass, "map")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 47.47, "longitude": -0.55}}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure(hass: HomeAssistant, mock_client: AsyncMock) -> None:
    """Reconfiguring stores the new address."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=ADDRESS.unique_id,
        title=ADDRESS.label,
        data={CONF_ADDRESS: ADDRESS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: ["waste"]},
    )
    entry.add_to_hass(hass)
    mock_client.async_nearest_address.return_value = OTHER_ADDRESS

    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "map"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"location": {"latitude": 47.50, "longitude": -0.58}}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == OTHER_ADDRESS.unique_id
    assert entry.title == OTHER_ADDRESS.label
    assert entry.data[CONF_ADDRESS] == OTHER_ADDRESS.as_dict()


async def test_options(hass: HomeAssistant) -> None:
    """Modules can be changed afterwards."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=ADDRESS.unique_id,
        data={CONF_ADDRESS: ADDRESS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: ["waste"]},
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_MODULES: []}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_MODULES: []}
