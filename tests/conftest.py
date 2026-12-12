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
from custom_components.data_angers.const import (
    API_BASE_URL,
    ATMO_DATA_URL,
    FEED_ALERTS,
    FEED_GTFS,
    FEED_TRIP_UPDATES,
    IRIGO_FEEDS,
)
from homeassistant.core import HomeAssistant

FIXTURES = Path(__file__).parent / "fixtures"
# Day the dated fixtures (calendar, opening hours) were recorded.
RECORDED_ON = date(2026, 12, 12)

# Square des Camélias, Beaucouzé: a public square of the address register.
BEAUCOUZE = (47.47413785, -0.63732946)
# Eiffel Tower, Paris: outside Angers Loire Métropole.
OUTSIDE = (48.8584, 2.2945)
# Timestamp of the recorded Irigo trip updates (Saturday 12/12/2026 15:37
# in Angers), recorded with the timetable and the alerts by
# scripts/record_irigo_fixtures.py.
IRIGO_RECORDED_AT = 1797086220
IRIGO_ETAG = 'W/"04003f252b2d61df42c2dfd21628a329"'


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


_DATE = re.compile(r"date'\d{4}-\d{2}-\d{2}'")


def _key(dataset: str, params: Any, *, any_date: bool = False) -> tuple:
    if params is None:  # Dataset metadata, not a records query.
        return dataset, None
    items = dict(params)
    if any_date and "where" in items:
        items["where"] = _DATE.sub("date'*'", items["where"])
    if any_date:
        # Atmo Data takes the days as parameters.
        for name in ("date", "date_historique"):
            if name in items:
                items[name] = "*"
    return dataset, frozenset(items.items())


_RECORDED = _recorder().fixtures(RECORDED_ON)
RECORDED_QUERIES = {_key(d, p): name for name, (d, p) in _RECORDED.items()}
# Same queries whatever the day: for tests where the clock moves on and the
# integration refreshes with later dates.
RECORDED_ANY_DAY = {_key(d, p, any_date=True): n for n, (d, p) in _RECORDED.items()}


def recorded_address(name: str) -> Address:
    """The first address of a recorded answer."""
    return Address.from_record(load_fixture(name)["results"][0])


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in every test."""


class Portal:
    """Settings of the fake portal."""

    # Answer dated queries recorded on another day (the clock moved on).
    any_day = False

    def __init__(self) -> None:
        """Serve the recorded answers as they are."""
        # Fixture name -> answer served instead of the recorded one.
        self.overrides: dict[str, dict[str, Any]] = {}


@pytest.fixture
def portal(aioclient_mock: AiohttpClientMocker) -> Portal:
    """Serve the recorded answers of data.angers.fr."""
    settings = Portal()

    async def respond(method: str, url: URL, data: Any) -> AiohttpClientMockResponse:
        parts = url.path.split("/")
        if parts[-1] == "records":
            dataset, query = parts[-2], url.query
        else:
            dataset, query = parts[-1], None
        name = RECORDED_QUERIES.get(_key(dataset, query))
        if name is None and settings.any_day:
            name = RECORDED_ANY_DAY.get(_key(dataset, query, any_date=True))
        if name is None:
            raise AssertionError(f"No recorded answer for {url}")
        payload = settings.overrides.get(name) or load_fixture(name)
        return AiohttpClientMockResponse(method, url, json=payload)

    async def respond_atmo(
        method: str, url: URL, data: Any
    ) -> AiohttpClientMockResponse:
        path = url.path.removeprefix(URL(ATMO_DATA_URL).path)
        key = _key(f"atmo:{path}", url.query, any_date=settings.any_day)
        recorded = RECORDED_ANY_DAY if settings.any_day else RECORDED_QUERIES
        name = recorded.get(key)
        if name is None:
            raise AssertionError(f"No recorded answer for {url}")
        payload = settings.overrides.get(name) or load_fixture(name)
        return AiohttpClientMockResponse(method, url, json=payload)

    aioclient_mock.get(re.compile(re.escape(API_BASE_URL)), side_effect=respond)
    aioclient_mock.post(f"{ATMO_DATA_URL}/login", json={"token": "test-token"})
    aioclient_mock.get(
        re.compile(re.escape(f"{ATMO_DATA_URL}/v2/")), side_effect=respond_atmo
    )
    return settings


def load_binary(name: str) -> bytes:
    """Load a recorded binary feed (GTFS zip, GTFS-RT protobuf)."""
    return (FIXTURES / name).read_bytes()


class IrigoFeeds:
    """Settings of the fake Irigo servers."""

    def __init__(self) -> None:
        """Serve the recorded feeds."""
        self.gtfs = load_binary("irigo_gtfs.zip")
        self.trip_updates: bytes | None = load_binary("irigo_trip_updates.pb")
        self.alerts: bytes | None = load_binary("irigo_alerts.pb")
        self.gtfs_requests: list[dict[str, str]] = []


@pytest.fixture
def irigo(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path: Path
) -> IrigoFeeds:
    """Serve the recorded Irigo feeds (GTFS, trip updates, alerts).

    The GTFS file is cached in a configuration folder of the test only.
    """
    hass.config.config_dir = str(tmp_path)
    feeds = IrigoFeeds()

    async def gtfs(method: str, url: URL, data: Any) -> AiohttpClientMockResponse:
        # The mocker records the headers of the call it is answering.
        headers = dict(aioclient_mock.mock_calls[-1][3] or {})
        feeds.gtfs_requests.append(headers)
        if headers.get("If-None-Match") == IRIGO_ETAG:
            return AiohttpClientMockResponse(method, url, status=304)
        return AiohttpClientMockResponse(
            method,
            url,
            response=feeds.gtfs,
            headers={"ETag": IRIGO_ETAG},
        )

    def feed(name: str):
        async def respond(
            method: str, url: URL, data: Any
        ) -> AiohttpClientMockResponse:
            payload = getattr(feeds, name)
            if payload is None:
                return AiohttpClientMockResponse(method, url, status=503)
            return AiohttpClientMockResponse(method, url, response=payload)

        return respond

    aioclient_mock.get(IRIGO_FEEDS[FEED_GTFS], side_effect=gtfs)
    aioclient_mock.get(IRIGO_FEEDS[FEED_TRIP_UPDATES], side_effect=feed("trip_updates"))
    aioclient_mock.get(IRIGO_FEEDS[FEED_ALERTS], side_effect=feed("alerts"))
    return feeds


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Do not set the entry up after the flow."""
    with patch(
        "custom_components.data_angers.async_setup_entry", return_value=True
    ) as mock:
        yield mock
