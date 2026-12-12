"""Common fixtures for Data Angers tests.

The tests run on answers recorded from data.angers.fr (tests/fixtures), served
by a fake portal that only answers the exact queries that were recorded by
scripts/record_fixtures.py. A query the integration sends differently fails
the test, so the recorded data and the code cannot drift apart silently.
"""

from __future__ import annotations

from collections.abc import Generator
from datetime import date
import importlib.util
import json
from pathlib import Path
import re
from types import ModuleType
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)
from yarl import URL

from custom_components.data_angers.api import Address
from custom_components.data_angers.const import API_BASE_URL

FIXTURES = Path(__file__).parent / "fixtures"
# Day the dated fixtures (calendar, opening hours) were recorded.
RECORDED_ON = date(2026, 12, 12)

# Square des Camélias, Beaucouzé: a public square of the address register.
BEAUCOUZE = (47.47413785, -0.63732946)
# Eiffel Tower, Paris: outside Angers Loire Métropole.
OUTSIDE = (48.8584, 2.2945)


def load_fixture(name: str) -> dict[str, Any]:
    """Load a recorded answer of data.angers.fr."""
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def _recorder() -> ModuleType:
    path = Path(__file__).parents[1] / "scripts" / "record_fixtures.py"
    spec = importlib.util.spec_from_file_location("record_fixtures", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RECORDED_QUERIES: dict[tuple[str, frozenset], str] = {
    (dataset, frozenset(params.items())): name
    for name, (dataset, params) in _recorder().fixtures(RECORDED_ON).items()
}


def recorded_address(name: str) -> Address:
    """The first address of a recorded answer."""
    return Address.from_record(load_fixture(name)["results"][0])


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in every test."""


@pytest.fixture
def portal(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Serve the recorded answers of data.angers.fr."""

    async def respond(method: str, url: URL, data: Any) -> AiohttpClientMockResponse:
        dataset = url.path.split("/")[-2]
        name = RECORDED_QUERIES.get((dataset, frozenset(url.query.items())))
        if name is None:
            raise AssertionError(f"No recorded answer for {url}")
        return AiohttpClientMockResponse(method, url, json=load_fixture(name))

    aioclient_mock.get(re.compile(re.escape(API_BASE_URL)), side_effect=respond)
    return aioclient_mock


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Do not set the entry up after the flow."""
    with patch(
        "custom_components.data_angers.async_setup_entry", return_value=True
    ) as mock:
        yield mock
