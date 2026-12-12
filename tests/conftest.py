"""Common fixtures for Data Angers tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.data_angers.api import Address

ADDRESS = Address(
    number="1",
    street="Rue de Test",
    commune="Angers",
    insee="49007",
    street_id="1234",
    fantoir="490071234",
    latitude=47.47,
    longitude=-0.55,
)
OTHER_ADDRESS = Address(
    number="1",
    street="Rue de Test",
    commune="Avrillé",
    insee="49015",
    street_id="5678",
    fantoir="490155678",
    latitude=47.50,
    longitude=-0.58,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in every test."""


@pytest.fixture
def mock_client() -> Generator[AsyncMock]:
    """Mock the data.angers.fr client used by the config flow."""
    with patch(
        "custom_components.data_angers.config_flow.DataAngersClient", autospec=True
    ) as client_cls:
        client = client_cls.return_value
        client.async_nearest_address.return_value = ADDRESS
        client.async_search_addresses.return_value = [ADDRESS]
        yield client


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Do not set the entry up after the flow."""
    with patch(
        "custom_components.data_angers.async_setup_entry", return_value=True
    ) as mock:
        yield mock
