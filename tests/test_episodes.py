"""Tests for the pollution episodes (Atmo Data), on the Air quality device."""

from __future__ import annotations

from datetime import date, datetime

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.data_angers.api import parse_episodes
from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    DOMAIN,
)
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from .conftest import RECORDED_ON, Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
ACCOUNT = {CONF_USERNAME: "test-user", CONF_PASSWORD: "test-password"}


@pytest.fixture
async def paris(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Angers time, on the day the fixtures were recorded."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(
        datetime(
            RECORDED_ON.year,
            RECORDED_ON.month,
            RECORDED_ON.day,
            10,
            tzinfo=dt_util.get_default_time_zone(),
        )
    )


async def _setup(
    hass: HomeAssistant, modules: list[str], account: dict | None = None
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={
            CONF_ADDRESS: CAMELIAS.as_dict(),
            CONF_LOCATION_SOURCE: "map",
            **(ACCOUNT if account is None else account),
        },
        options={CONF_MODULES: modules},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _state(hass: HomeAssistant, key: str):
    entity_id = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{CAMELIAS.unique_id}_{key}"
    )
    assert entity_id, key
    state = hass.states.get(entity_id)
    assert state is not None, key
    return state


def _with_episode(day: str, pollutant: str, state: str) -> dict:
    payload = load_fixture("atmo_episodes_49")
    for feature in payload["features"]:
        props = feature["properties"]
        if props["date_ech"] == day and props["lib_pol"] == pollutant:
            props["etat"] = state
    return payload


def test_parse_episodes() -> None:
    """Labels differ between AASQA: they are normalised."""
    episodes = parse_episodes(
        {
            "features": [
                {
                    "properties": {
                        "date_ech": "2026-12-12",
                        "lib_pol": "PARTICULES PM10",
                        "etat": "INFORMATION ET RECOMMANDATION",
                        "lib_zone": "Maine-et-Loire",
                        "date_maj": "2026-12-12T13:19:05.715Z",
                    }
                },
                {
                    "properties": {
                        "date_ech": "2026-12-12",
                        "lib_pol": "Ozone",
                        "etat": "alerte",
                    }
                },
                {
                    "properties": {
                        "date_ech": "2026-12-12",
                        "lib_pol": "Benzène",
                        "etat": "NOUVEL ETAT",
                    }
                },
                {"properties": {"lib_pol": "Ozone"}},
            ]
        }
    )
    assert [(e.pollutant, e.level) for e in episodes] == [
        ("Benzène", None),
        ("o3", "alert"),
        ("pm10", "information"),
    ]
    assert episodes[2].day == date(2026, 12, 12)
    assert episodes[2].zone == "Maine-et-Loire"
    assert episodes[2].updated.isoformat() == "2026-12-12T13:19:05.715000+00:00"


@pytest.mark.usefixtures("paris")
async def test_no_episode(
    hass: HomeAssistant, portal: Portal, aioclient_mock: AiohttpClientMocker
) -> None:
    """Maine-et-Loire on 12/12/2026: no procedure, today or tomorrow."""
    entry = await _setup(hass, ["episodes"])
    today = _state(hass, "pollution_episode")
    assert today.state == "off"
    assert today.attributes["level"] == "none"
    assert today.attributes["pollutants"] == []
    assert today.attributes["zone"] == "Maine-et-Loire"
    assert today.attributes["date"] == "2026-12-12"
    tomorrow = _state(hass, "pollution_episode_tomorrow")
    assert tomorrow.state == "off"
    assert tomorrow.attributes["date"] == "2026-12-13"
    # On the Air quality device, by department.
    entity = er.async_get(hass).async_get(today.entity_id)
    device = dr.async_get(hass).async_get(entity.device_id)
    assert (DOMAIN, f"{entry.entry_id}_air") in device.identifiers
    query = next(c for c in aioclient_mock.mock_calls if "episodes" in c[1].path)
    assert query[1].query["code_zone"] == "49"


@pytest.mark.usefixtures("paris")
async def test_episode_tomorrow(hass: HomeAssistant, portal: Portal) -> None:
    """An ozone alert tomorrow."""
    portal.overrides["atmo_episodes_49"] = _with_episode(
        "2026-12-13", "Ozone", "ALERTE SUR PERSISTANCE"
    )
    await _setup(hass, ["air", "episodes"])
    assert _state(hass, "pollution_episode").state == "off"
    tomorrow = _state(hass, "pollution_episode_tomorrow")
    assert tomorrow.state == "on"
    assert tomorrow.attributes["level"] == "alert_persistence"
    assert tomorrow.attributes["pollutants"] == ["o3"]


@pytest.mark.usefixtures("paris")
async def test_one_login_for_both_modules(
    hass: HomeAssistant, portal: Portal, aioclient_mock: AiohttpClientMocker
) -> None:
    """Pollen and episodes share the Atmo Data token."""
    await _setup(hass, ["episodes", "pollen"])
    logins = [c for c in aioclient_mock.mock_calls if c[1].path.endswith("/login")]
    assert len(logins) == 1


async def test_no_account(hass: HomeAssistant, portal: Portal) -> None:
    """Without an account, Home Assistant asks for one."""
    entry = await _setup(hass, ["air", "episodes"], account={})
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == [SOURCE_REAUTH]
