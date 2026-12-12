"""Tests for the pollen module: Atmo Data pollen index and the pollinarium."""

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
    PollenLevel,
    parse_bool,
    parse_pollen_index,
    pollen_level,
    slugify,
)
from custom_components.data_angers.const import (
    ATMO_DATA_URL,
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_POLLEN_SPECIES,
    DOMAIN,
)
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .conftest import RECORDED_ON, Portal, load_fixture, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
ACCOUNT = {CONF_USERNAME: "test@example.com", CONF_PASSWORD: "test-password"}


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
    hass: HomeAssistant, account: dict | None = None, **options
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
        options={CONF_MODULES: ["pollen"], **options},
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
    ("value", "concentration", "expected"),
    [
        (1, 0, PollenLevel("very_low", 1, 0.0)),
        ("3", 25.5, PollenLevel("moderate", 3, 25.5)),
        (6, None, PollenLevel("extremely_high", 6, None)),
        (0, 0, PollenLevel(None, None, 0.0)),
        (None, None, PollenLevel(None, None, None)),
    ],
)
def test_pollen_level(value, concentration, expected: PollenLevel) -> None:
    """Levels 1 to 6; 0 (unavailable) gives no level."""
    assert pollen_level(value, concentration) == expected


def test_parse_pollen_index() -> None:
    """The documented example of Atmo Data: levels, taxa and responsible pollen."""
    payload = {
        "features": [
            {
                "properties": {
                    "date_maj": "2025-01-21T09:46:37.366+01:00",
                    "alerte": True,
                    "code_ambr": 1,
                    "code_arm": 1,
                    "code_aul": 1,
                    "code_boul": 2,
                    "code_gram": 2,
                    "code_oliv": 2,
                    "code_qual": "2",
                    "conc_boul": 52,
                    "conc_gram": 11,
                    "date_ech": "2024-05-05",
                    "pollen_resp": "BETULA GRAMINEE OLEA",
                    "source": "AtmoSud",
                }
            },
            {"properties": {"date_ech": None}},
        ]
    }
    (forecast,) = parse_pollen_index(payload)
    assert forecast.day == date(2024, 5, 5)
    assert forecast.index == PollenLevel("low", 2, None)
    assert forecast.taxa["birch"] == PollenLevel("low", 2, 52.0)
    assert forecast.taxa["ragweed"].level == "very_low"
    assert forecast.responsible == ["birch", "grass", "olive"]
    assert forecast.alert is True
    assert forecast.source == "AtmoSud"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, True),
        (False, False),
        ("true", True),
        ("false", False),
        ("False", False),
        ("0", False),
        ("1", True),
        (1, True),
        (0, False),
        (None, False),
        ("", False),
    ],
)
def test_parse_bool(value, expected: bool) -> None:
    """The alert flag is read the same whatever its form."""
    assert parse_bool(value) is expected


def test_slugify() -> None:
    """Species keys are ASCII identifiers."""
    assert slugify("Cupressocyparis leylandii") == "cupressocyparis_leylandii"
    assert slugify("Ray-grass") == "ray_grass"
    assert slugify("Chêne") == "chene"


# Pollen index ------------------------------------------------------------


@pytest.mark.usefixtures("paris")
async def test_pollen_index(
    hass: HomeAssistant, portal: Portal, aioclient_mock: AiohttpClientMocker
) -> None:
    """Index and taxa of Beaucouzé, as Atmo France gave them on 12/12/2026."""
    await _setup(hass)

    index = _state(hass, "sensor", "pollen_index")
    assert index.state == "very_low"
    assert index.attributes["value"] == 1
    assert index.attributes["date"] == "2026-12-12"
    assert index.attributes["alert"] is False
    # Atmo France names all six taxa at "very low": none is responsible.
    assert index.attributes["responsible"] == []
    assert index.attributes["source"] == "Air Pays de la Loire"
    assert index.attributes["options"][-1] == "extremely_high"
    alert = _state(hass, "binary_sensor", "pollen_alert")
    assert alert.state == "off"
    assert alert.entity_id == "binary_sensor.pollen_alert"

    ragweed = _state(hass, "sensor", "pollen_index_ragweed")
    assert ragweed.state == "very_low"
    assert ragweed.attributes["concentration"] == 0
    assert ragweed.attributes["concentration_unit"] == "grains/m³"
    assert _state(hass, "sensor", "pollen_index_tomorrow").attributes["date"] == (
        "2026-12-13"
    )
    registry = er.async_get(hass)
    for key in (
        "pollen_index_birch_tomorrow",
        "pollen_index_day_after",
        "pollen_index_value",
    ):
        entry = registry.async_get(_entity_id(hass, "sensor", key))
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION, key

    # The concentration is a measurement, without device class.
    concentration = _state(hass, "sensor", "pollen_concentration_ragweed")
    assert concentration.state == "0.0"
    assert concentration.attributes["unit_of_measurement"] == "grains/m³"
    assert concentration.attributes["state_class"] == "measurement"
    assert "device_class" not in concentration.attributes
    assert concentration.entity_id == "sensor.pollen_ragweed_concentration"

    # Logged in once, then the token is sent with the query.
    logins = [c for c in aioclient_mock.mock_calls if c[1].path.endswith("/login")]
    assert len(logins) == 1
    assert logins[0][2] == ACCOUNT | {"username": "test@example.com"}
    query = next(c for c in aioclient_mock.mock_calls if "pollens" in c[1].path)
    assert query[3]["Authorization"] == "Bearer test-token"


@pytest.mark.usefixtures("paris")
async def test_pollen_index_disabled_sensors(
    hass: HomeAssistant, portal: Portal
) -> None:
    """The day after tomorrow and the numeric index, once enabled."""
    registry = er.async_get(hass)
    for key in ("pollen_index_day_after", "pollen_index_value"):
        registry.async_get_or_create(
            "sensor", DOMAIN, f"{CAMELIAS.unique_id}_{key}", disabled_by=None
        )
    await _setup(hass)
    day_after = _state(hass, "sensor", "pollen_index_day_after")
    assert day_after.state == "very_low"
    assert day_after.attributes["date"] == "2026-12-14"
    value = _state(hass, "sensor", "pollen_index_value")
    assert value.state == "1"
    assert value.attributes["state_class"] == "measurement"


async def test_pollen_index_midnight(
    hass: HomeAssistant, portal: Portal, freezer: FrozenDateTimeFactory
) -> None:
    """At midnight, tomorrow becomes today and the day after becomes tomorrow."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(_at(23, 30))
    await _setup(hass)
    freezer.move_to(_at(0, 0, date(2026, 12, 13)) + timedelta(seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _state(hass, "sensor", "pollen_index").attributes["date"] == "2026-12-13"
    tomorrow = _state(hass, "sensor", "pollen_index_tomorrow")
    assert tomorrow.attributes["date"] == "2026-12-14"
    assert tomorrow.state == "very_low"


@pytest.mark.usefixtures("paris")
async def test_no_account(hass: HomeAssistant, portal: Portal) -> None:
    """Without an Atmo Data account, the entry asks for one."""
    entry = await _setup(hass, account={})
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == [SOURCE_REAUTH]


@pytest.mark.usefixtures("paris")
async def test_refused_account(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    request: pytest.FixtureRequest,
) -> None:
    """A refused account starts the re-authentication."""
    # Registered before the portal's mocks, so it answers first.
    aioclient_mock.post(f"{ATMO_DATA_URL}/login", status=401)
    request.getfixturevalue("portal")
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == [SOURCE_REAUTH]


# Pollinarium -------------------------------------------------------------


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
    assert birch.entity_id == "binary_sensor.pollen_bouleau_emitting"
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
async def test_pollen_season(hass: HomeAssistant, portal: Portal) -> None:
    """Above "very low", the responsible pollen and the alert show."""
    payload = load_fixture("atmo_pollens_beaucouze")
    props = next(
        f["properties"]
        for f in payload["features"]
        if f["properties"]["date_ech"].startswith("2026-12-12")
    )
    props.update(code_qual=4, code_boul=4, pollen_resp="BETULA", alerte="true")
    portal.overrides["atmo_pollens_beaucouze"] = payload
    await _setup(hass)
    index = _state(hass, "sensor", "pollen_index")
    assert index.state == "high"
    assert index.attributes["responsible"] == ["birch"]
    assert _state(hass, "binary_sensor", "pollen_alert").state == "on"


@pytest.mark.usefixtures("paris")
async def test_pollen_options(hass: HomeAssistant, portal: Portal) -> None:
    """Unticking a species in the Pollen device removes its binary sensor."""
    entry = await _setup(
        hass, **{CONF_POLLEN_SPECIES: ["betula_pendula", "quercus_robur"]}
    )
    assert _entity_id(hass, "binary_sensor", "pollen_quercus_robur")
    # Migrated from the options of 0.4.x to a Pollen device.
    pollen = next(iter(entry.subentries.values()))
    assert dict(pollen.data) == {
        "kind": "pollen",
        CONF_POLLEN_SPECIES: ["betula_pendula", "quercus_robur"],
    }
    result = await entry.start_subentry_reconfigure_flow(hass, pollen.subentry_id)
    assert result["step_id"] == "pollen"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {CONF_POLLEN_SPECIES: ["betula_pendula"]}
    )
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert _entity_id(hass, "binary_sensor", "pollen_quercus_robur") is None
    assert _state(hass, "binary_sensor", "pollen_betula_pendula").state == "off"
