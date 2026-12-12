"""Tests for the air and pollen module, on answers recorded from data.angers.fr."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import re

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.data_angers.api import AirIndex, air_index, slugify
from custom_components.data_angers.const import (
    API_BASE_URL,
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_POLLEN_SPECIES,
    DOMAIN,
)
from custom_components.data_angers.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .conftest import RECORDED_ON, Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")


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


async def _setup(
    hass: HomeAssistant, modules: list[str] | None = None, **options
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: modules or ["air"], **options},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _entity_id(hass: HomeAssistant, domain: str, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(
        domain, DOMAIN, f"{CAMELIAS.unique_id}_{key}"
    )


def _state(hass: HomeAssistant, domain: str, key: str):
    entity_id = _entity_id(hass, domain, key)
    assert entity_id, key
    state = hass.states.get(entity_id)
    assert state is not None, key
    return state


def _emitting(*names: str) -> dict:
    """The recorded pollinarium, with some species emitting pollen."""
    payload = load_fixture("pollinarium")
    for record in payload["results"]:
        if record["name"] in names:
            record["state"] = 1
            record["value"] = "émission"
    return payload


# Parsing -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "value", "color", "expected"),
    [
        ("moyen", 2, "#50ccaa", AirIndex("medium", 2, "#50ccaa")),
        ("dégradé", 3, "#f0e641", AirIndex("degraded", 3, "#f0e641")),
        # The value decides, whatever the label says.
        ("bon", 4, "#ff5050", AirIndex("poor", 4, "#ff5050")),
        ("événement", 7, "#888888", AirIndex("event", 7, "#888888")),
        # Without a value, the label is used.
        ("Très mauvais", None, None, AirIndex("very_poor", None, None)),
        # 0 means unavailable; unknown values and labels give no level.
        ("indisponible", 0, "#dddddd", AirIndex(None, None, None)),
        ("nouveau", 9, "#000000", AirIndex(None, None, None)),
        (None, None, None, AirIndex(None, None, None)),
    ],
)
def test_air_index(label, value, color, expected: AirIndex) -> None:
    """Levels come from the numeric value, then from the French label."""
    index = air_index(label, value, color)
    if expected.level is None:
        assert index.level is None
        assert index.value is None
    elif expected.value is None:
        assert index.level == expected.level
    else:
        assert index == expected


def test_slugify() -> None:
    """Species keys are ASCII identifiers."""
    assert slugify("Cupressocyparis leylandii") == "cupressocyparis_leylandii"
    assert slugify("Ray-grass") == "ray_grass"
    assert slugify("Chêne") == "chene"


# Entities ----------------------------------------------------------------


@pytest.mark.usefixtures("paris")
async def test_air_quality(hass: HomeAssistant, portal: Portal) -> None:
    """Index and sub-indices of Beaucouzé, as on airpl.org on 12/12/2026."""
    await _setup(hass)

    today = _state(hass, "sensor", "air_quality")
    assert today.state == "medium"
    assert today.attributes["value"] == 2
    assert today.attributes["color"] == "#50ccaa"
    assert today.attributes["date"] == "2026-12-12"
    assert today.attributes["updated"] == "2026-12-12"
    assert today.attributes["device_class"] == "enum"
    assert today.attributes["options"][0] == "good"

    assert _state(hass, "sensor", "air_quality_o3").state == "medium"
    for pollutant in ("pm25", "pm10", "no2", "so2"):
        sub = _state(hass, "sensor", f"air_quality_{pollutant}")
        assert sub.state == "good", pollutant
        assert sub.attributes["value"] == 1

    tomorrow = _state(hass, "sensor", "air_quality_tomorrow")
    assert tomorrow.state == "medium"
    assert tomorrow.attributes["date"] == "2026-12-13"

    # Tomorrow's sub-indices exist but are disabled by default.
    registry = er.async_get(hass)
    entry = registry.async_get(_entity_id(hass, "sensor", "air_quality_o3_tomorrow"))
    assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_air_quality_midnight(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """At midnight, tomorrow's forecast becomes today's."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(_at(23, 0))
    await _setup(hass)
    assert _state(hass, "sensor", "air_quality").attributes["date"] == "2026-12-12"

    # The hourly refresh also runs: the query then starts on the 13th.
    portal.any_day = True
    freezer.move_to(_at(0, 0, date(2026, 12, 13)) + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _state(hass, "sensor", "air_quality").attributes["date"] == "2026-12-13"
    assert _state(hass, "sensor", "air_quality").state == "medium"
    # Not published yet.
    assert _state(hass, "sensor", "air_quality_tomorrow").state == STATE_UNKNOWN


@pytest.mark.usefixtures("paris")
async def test_pollen(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """Species in emission, and a binary sensor for each chosen species."""
    entry = await _setup(hass, **{CONF_POLLEN_SPECIES: ["betula_pendula"]})

    count = _state(hass, "sensor", "pollen_emitting")
    assert count.state == "0"
    assert count.attributes["species"] == []
    assert count.attributes["updated"] == "2026-12-11T17:00:12.669000+00:00"

    birch = _state(hass, "binary_sensor", "pollen_betula_pendula")
    assert birch.state == "off"
    assert birch.attributes["latin_name"] == "Betula pendula"
    assert birch.attributes["group"] == "Arbre"
    assert birch.attributes["status"] == "pas d'émission"
    # Only the chosen species get a binary sensor.
    assert _entity_id(hass, "binary_sensor", "pollen_quercus_robur") is None

    # Spring: birch and oak emit pollen.
    portal.overrides["pollinarium"] = _emitting("Bouleau", "Chêne")
    await entry.runtime_data.pollen.async_refresh()
    await hass.async_block_till_done()
    count = _state(hass, "sensor", "pollen_emitting")
    assert count.state == "2"
    assert count.attributes["species"] == ["Bouleau", "Chêne"]
    assert count.attributes["groups"] == ["Arbre"]
    assert _state(hass, "binary_sensor", "pollen_betula_pendula").state == "on"


@pytest.mark.usefixtures("paris")
async def test_pollen_options(hass: HomeAssistant, portal: Portal) -> None:
    """Unticking a species removes its binary sensor."""
    entry = await _setup(
        hass, **{CONF_POLLEN_SPECIES: ["betula_pendula", "quercus_robur"]}
    )
    assert _entity_id(hass, "binary_sensor", "pollen_quercus_robur")

    hass.config_entries.async_update_entry(
        entry,
        options={CONF_MODULES: ["air"], CONF_POLLEN_SPECIES: ["betula_pendula"]},
    )
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert _entity_id(hass, "binary_sensor", "pollen_quercus_robur") is None
    assert _state(hass, "binary_sensor", "pollen_betula_pendula").state == "off"


@pytest.mark.usefixtures("paris")
async def test_waste_and_air(hass: HomeAssistant, portal: Portal) -> None:
    """Both modules together, each with its own device."""
    entry = await _setup(hass, ["waste", "air"])
    assert _state(hass, "sensor", "air_quality").state == "medium"
    assert _state(hass, "sensor", "next_collection_om").state == "2026-12-17"
    devices = {
        e.device_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    }
    assert len(devices) == 2

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["air_quality"]["2026-12-12"]["index"] == "medium"
    assert diagnostics["air_quality"]["2026-12-12"]["o3"] == "medium"
    assert diagnostics["pollen"]["species"]["betula_pendula"] == [0, "pas d'émission"]

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.usefixtures("paris")
async def test_air_offline(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The entry is retried later when the portal does not answer."""
    aioclient_mock.get(re.compile(re.escape(API_BASE_URL)), status=503)
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
