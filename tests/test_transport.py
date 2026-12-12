"""Tests of the Irigo module in Home Assistant, on recorded feeds."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LINES,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_STOP_IDS,
    CONF_STOP_NAME,
    DOMAIN,
    SUBENTRY_STOP,
)
from custom_components.data_angers.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)

from .conftest import (
    IRIGO_ETAG,
    IRIGO_RECORDED_AT,
    IrigoFeeds,
    Portal,
    recorded_address,
)

CAMELIAS = recorded_address("address_nearest_beaucouze")
NOW = datetime.fromtimestamp(IRIGO_RECORDED_AT, UTC)
ROUAIRIE = {
    CONF_STOP_NAME: "Rouairie",
    CONF_STOP_IDS: ["ROUAIR-E", "ROUAIRIE"],
    CONF_LINES: [],
}
RALLIEMENT_C1 = {
    CONF_STOP_NAME: "Ralliement",
    CONF_STOP_IDS: ["1RALL", "2RALL"],
    CONF_LINES: ["C_1"],
}


@pytest.fixture
async def recorded_time(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Angers time, when the Irigo feeds were recorded."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(NOW)


async def _setup(
    hass: HomeAssistant, *stops: dict, modules: list[str] | None = None
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=CAMELIAS.unique_id,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: modules or []},
        subentries_data=[
            ConfigSubentryData(
                data=stop,
                subentry_type=SUBENTRY_STOP,
                title=stop[CONF_STOP_NAME],
                unique_id=stop[CONF_STOP_NAME],
            )
            for stop in stops
        ],
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _subentry_id(entry: MockConfigEntry, name: str) -> str:
    return next(s.subentry_id for s in entry.subentries.values() if s.title == name)


def _state(
    hass: HomeAssistant, entry: MockConfigEntry, domain: str, stop: str, key: str
):
    unique_id = f"{CAMELIAS.unique_id}_irigo_{_subentry_id(entry, stop)}_{key}"
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, unique_id)
    assert entity_id, unique_id
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


# Subentry flow ---------------------------------------------------------------


@pytest.mark.usefixtures("recorded_time")
async def test_add_nearest_stop(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """Without a name, the stops closest to the location; all lines kept."""
    entry = await _setup(hass)
    # No stop yet: nothing downloaded.
    assert irigo.gtfs_requests == []
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_STOP), context={"source": "user"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["description_placeholders"] == {"address": CAMELIAS.label}
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["step_id"] == "stop"
    options = result["data_schema"].schema["stop"].config["options"]
    assert options[0]["label"].startswith("Rouairie · 8 · ")
    assert options[0]["label"].endswith(" m")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"stop": "0"}
    )
    assert result["step_id"] == "lines"
    assert result["description_placeholders"] == {"stop": "Rouairie"}
    labels = [
        o["label"] for o in result["data_schema"].schema["lines"].config["options"]
    ]
    assert labels == [
        "8 → LES PONTS-DE-CÉ Moulin-Marcille / SORGES",
        "8 → BEAUCOUZÉ Haute Roche",
    ]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"lines": ["08_0", "08_1"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Rouairie"
    assert dict(subentry.data) == ROUAIRIE
    # The entry was reloaded with the stop.
    state = _state(hass, entry, "sensor", "Rouairie", "next_departure")
    assert state.state not in ("unknown", STATE_UNAVAILABLE)


@pytest.mark.usefixtures("recorded_time")
async def test_add_stop_by_name(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """Search by name, one direction only; a followed stop is not offered."""
    entry = await _setup(hass, ROUAIRIE)
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_STOP), context={"source": "user"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"search": "rouairie"}
    )
    assert result["errors"] == {"base": "stop_not_found"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"search": "inconnu"}
    )
    assert result["errors"] == {"base": "stop_not_found"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"search": "ralliement"}
    )
    options = result["data_schema"].schema["stop"].config["options"]
    assert [o["label"] for o in options] == ["Ralliement · C"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"stop": "0"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"lines": []}
    )
    assert result["errors"] == {"base": "no_line"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"lines": ["C_1"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    subentry = entry.subentries[_subentry_id(entry, "Ralliement")]
    assert dict(subentry.data) == RALLIEMENT_C1


@pytest.mark.usefixtures("recorded_time")
async def test_reconfigure_lines(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """The lines of a stop can be changed."""
    entry = await _setup(hass, ROUAIRIE)
    subentry_id = _subentry_id(entry, "Rouairie")
    result = await entry.start_subentry_reconfigure_flow(hass, subentry_id)
    assert result["step_id"] == "lines"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"lines": ["08_1"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.subentries[subentry_id].data[CONF_LINES] == ["08_1"]


async def test_stop_without_module(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """Stops can be added whatever the modules ticked (no restart needed)."""
    entry = await _setup(hass, modules=["air"])
    assert SUBENTRY_STOP in entry.supported_subentry_types
    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_STOP), context={"source": "user"}
    )
    assert result["step_id"] == "user"


# Entities ------------------------------------------------------------------


@pytest.mark.usefixtures("recorded_time")
async def test_stop_entities(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """One device per stop: next departure, one sensor per line, disruption."""
    entry = await _setup(hass, ROUAIRIE, RALLIEMENT_C1)
    stop = _state(hass, entry, "sensor", "Rouairie", "next_departure")
    registered = er.async_get(hass).async_get(stop.entity_id)
    assert registered is not None
    assert registered.config_subentry_id == _subentry_id(entry, "Rouairie")
    device = dr.async_get(hass).async_get(registered.device_id)
    assert device is not None
    assert device.name == "Irigo Rouairie"
    assert device.manufacturer == "Irigo"

    assert stop.entity_id == "sensor.irigo_rouairie_next_departure"
    first = datetime.fromisoformat(stop.state)
    assert NOW < first < NOW + timedelta(hours=1)
    attributes = stop.attributes
    assert attributes["line"] == "8"
    assert attributes["realtime"] is True
    assert attributes["delay"] > 0
    assert len(attributes["departures"]) == 10
    assert attributes["realtime_feed"] is True

    line = _state(hass, entry, "sensor", "Rouairie", "line_08_1")
    assert line.entity_id == "sensor.irigo_rouairie_line_8_beaucouze_haute_roche"
    assert line.attributes["destination"] == "BEAUCOUZÉ Haute Roche"
    assert line.attributes["line_color"] == "#E50076"
    assert len(line.attributes["departures"]) == 3
    assert line.attributes["icon"] == "mdi:bus"

    # Ralliement: line C to Roseraie only, skipped during the tram incident.
    tram = _state(hass, entry, "sensor", "Ralliement", "line_C_1")
    assert tram.attributes["icon"] == "mdi:tram"
    assert hass.states.get("sensor.irigo_ralliement_line_c_belle_beille_campus") is None
    # The tram of 15:37 (13 minutes late) still served it, the next ones not.
    departures = tram.attributes["departures"]
    assert departures[0]["delay"] == 13
    assert datetime.fromisoformat(departures[1]["time"]) > NOW + timedelta(minutes=50)

    disruption = _state(hass, entry, "binary_sensor", "Ralliement", "disruption")
    assert disruption.state == STATE_ON
    titles = [a["title"] for a in disruption.attributes["alerts"]]
    assert "Incident Tramway : Lignes ABC > service modifié le 12/12" in titles
    tram_alert = next(
        a for a in disruption.attributes["alerts"] if a["title"].startswith("Incident")
    )
    assert tram_alert["lines"] == ["A", "B", "C"] or tram_alert["lines"] == ["C"]
    rouairie = _state(hass, entry, "binary_sensor", "Rouairie", "disruption")
    assert "Incident Tramway : Lignes ABC > service modifié le 12/12" not in [
        a["title"] for a in rouairie.attributes["alerts"]
    ]


@pytest.mark.usefixtures("recorded_time")
async def test_without_realtime(
    hass: HomeAssistant,
    portal: Portal,
    irigo: IrigoFeeds,
    freezer: FrozenDateTimeFactory,
) -> None:
    """When the real-time feeds fail, the timetable is used."""
    entry = await _setup(hass, ROUAIRIE)
    irigo.trip_updates = None
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    stop = _state(hass, entry, "sensor", "Rouairie", "next_departure")
    assert stop.state != STATE_UNAVAILABLE
    assert stop.attributes["realtime"] is False
    assert stop.attributes["realtime_feed"] is False
    # The alerts already known are kept.
    disruption = _state(hass, entry, "binary_sensor", "Rouairie", "disruption")
    assert disruption.state == STATE_ON


@pytest.mark.usefixtures("recorded_time")
async def test_gtfs_cache(
    hass: HomeAssistant,
    portal: Portal,
    irigo: IrigoFeeds,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The GTFS file is downloaded once, then checked once a day."""
    await _setup(hass, ROUAIRIE)
    assert irigo.gtfs_requests == [{"User-Agent": irigo.gtfs_requests[0]["User-Agent"]}]
    freezer.tick(timedelta(minutes=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(irigo.gtfs_requests) == 1
    freezer.tick(timedelta(hours=24))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    print("DBG", irigo.gtfs_requests)
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    print("DBG2", irigo.gtfs_requests)
    assert len(irigo.gtfs_requests) == 2
    assert irigo.gtfs_requests[1]["If-None-Match"] == IRIGO_ETAG


@pytest.mark.usefixtures("recorded_time")
async def test_stop_gone(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """A stop missing from a new timetable raises a repair issue."""
    gone = {CONF_STOP_NAME: "Ancien arrêt", CONF_STOP_IDS: ["OLD"], CONF_LINES: []}
    entry = await _setup(hass, gone)
    subentry_id = _subentry_id(entry, "Ancien arrêt")
    issue = ir.async_get(hass).async_get_issue(DOMAIN, f"stop_not_found_{subentry_id}")
    assert issue is not None
    assert issue.translation_placeholders == {"stop": "Ancien arrêt"}
    state = _state(hass, entry, "binary_sensor", "Ancien arrêt", "disruption")
    assert state.state == STATE_UNAVAILABLE
    result = await entry.start_subentry_reconfigure_flow(hass, subentry_id)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "stop_gone"


@pytest.mark.usefixtures("recorded_time")
async def test_diagnostics(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """Diagnostics show the stops, the GTFS file and the next departures."""
    entry = await _setup(hass, ROUAIRIE)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    transport = diagnostics["transport"]
    assert transport["stops"]["Rouairie"][CONF_STOP_NAME] == "Rouairie"
    assert transport["gtfs"]["etag"] == IRIGO_ETAG
    assert transport["feed_end"] == "2027-03-10"
    assert transport["realtime"] is True
    assert len(transport["departures"]["Rouairie"]) == 5
    disruption = _state(hass, entry, "binary_sensor", "Rouairie", "disruption")
    assert disruption.state in (STATE_ON, STATE_OFF)


@pytest.mark.usefixtures("recorded_time")
async def test_stop_points_changed(
    hass: HomeAssistant, portal: Portal, irigo: IrigoFeeds
) -> None:
    """Stops are found by name when their stop points change."""
    moved = {**ROUAIRIE, CONF_STOP_IDS: ["OLD-ID"]}
    entry = await _setup(hass, moved)
    stop = _state(hass, entry, "sensor", "Rouairie", "next_departure")
    assert stop.state not in ("unknown", STATE_UNAVAILABLE)
    assert stop.attributes["stop_ids"] == ["ROUAIR-E", "ROUAIRIE"]
