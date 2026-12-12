"""Tests of the Irigo timetable and real-time parsing, on recorded feeds.

The feeds were recorded on Saturday 12/12/2026 at 15:37 in Angers, during a
tram incident (lines A, B and C, service modified from 15:30 to 17:00): the
trams skipped Ralliement.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.data_angers.api import irigo_feeds
from custom_components.data_angers.const import (
    FEED_ALERTS,
    FEED_GTFS,
    FEED_TRIP_UPDATES,
    FEED_VEHICLES,
    IRIGO_FEEDS,
)
from custom_components.data_angers.irigo import (
    GtfsError,
    RealtimeError,
    Timetable,
    next_departures,
    parse_alerts,
    parse_gtfs,
    parse_trip_updates,
)

from .conftest import BEAUCOUZE, FIXTURES, IRIGO_RECORDED_AT, load_binary, load_fixture

NOW = datetime.fromtimestamp(IRIGO_RECORDED_AT, UTC)
ROUAIRIE = ("ROUAIR-E", "ROUAIRIE")
RALLIEMENT = ("1RALL", "2RALL")


@pytest.fixture(scope="module")
def timetable() -> Timetable:
    """The recorded timetable, following Rouairie and Ralliement."""
    return parse_gtfs(str(FIXTURES / "irigo_gtfs.zip"), ROUAIRIE + RALLIEMENT)


def test_feeds_from_portal() -> None:
    """The feed addresses come from the dataset; SIRI is not used."""
    feeds = irigo_feeds(load_fixture("irigo_feeds")["results"])
    assert feeds == IRIGO_FEEDS
    moved = irigo_feeds(
        [
            {"description": "Irigo GTFS", "url": "https://example.org/new.zip"},
            {"description": "Irigo GTFS RT Trip Updates", "url": "http://insecure"},
        ]
    )
    assert moved[FEED_GTFS] == "https://example.org/new.zip"
    assert moved[FEED_TRIP_UPDATES] == IRIGO_FEEDS[FEED_TRIP_UPDATES]
    assert moved[FEED_ALERTS] == IRIGO_FEEDS[FEED_ALERTS]
    assert moved[FEED_VEHICLES] == IRIGO_FEEDS[FEED_VEHICLES]


def test_stops(timetable: Timetable) -> None:
    """Stop points are grouped by name, with both directions."""
    rouairie = timetable.stop_area("Rouairie")
    assert rouairie is not None
    assert rouairie.stop_ids == ROUAIRIE
    assert [a.name for a in timetable.search("RALLIE")] == ["Ralliement"]
    # Accents ignored.
    assert "Vauragère" in [a.name for a in timetable.search("vaurag")]
    nearest = timetable.nearest(*BEAUCOUZE, 3)
    assert [a.name for a, _ in nearest][:2] == ["Rouairie", "Vauragère"]
    assert 150 < nearest[0][1] < 250
    assert timetable.stop_area("Arrêt inconnu") is None


def test_lines(timetable: Timetable) -> None:
    """Lines and directions at a stop, with their destinations."""
    lines = timetable.lines(ROUAIRIE)
    assert [line.key for line in lines] == ["08_0", "08_1"]
    assert lines[0].headsigns[0] == "LES PONTS-DE-CÉ Moulin-Marcille"
    assert "SORGES" in lines[0].headsigns
    assert lines[1].destination == "BEAUCOUZÉ Haute Roche"
    # Trams come first.
    assert timetable.routes["C"].is_tram
    assert [line.key for line in timetable.lines(RALLIEMENT)] == ["C_0", "C_1"]


def test_terminus_has_no_departure(timetable: Timetable) -> None:
    """At the end of the line, buses only drop off."""
    terminus = timetable.stop_area("Haute Roche")
    assert terminus is not None
    keys = {line.key for line in timetable.lines(terminus.stop_ids)}
    assert keys == {"08_0"}


def test_theoretical_departures(timetable: Timetable) -> None:
    """Without real time, the timetable of Saturday."""
    departures = next_departures(timetable, ROUAIRIE, None, NOW, lines={"08_1"})
    assert departures
    assert all(not d.realtime and d.delay == 0 for d in departures)
    assert all(d.headsign == "BEAUCOUZÉ Haute Roche" for d in departures)
    first = departures[0]
    assert first.expected >= NOW - timedelta(minutes=1)
    # Every 26 minutes or so on Saturday afternoon.
    assert departures[1].expected - first.expected < timedelta(minutes=40)


def test_realtime_departures(timetable: Timetable) -> None:
    """Real-time times replace the theoretical ones, with the delay."""
    realtime = parse_trip_updates(load_binary("irigo_trip_updates.pb"))
    assert realtime.timestamp == NOW
    departures = next_departures(timetable, ROUAIRIE, realtime, NOW)
    first = departures[0]
    assert first.realtime
    assert first.route_id == "08"
    assert first.delay is not None and first.delay > 0
    assert first.scheduled is not None
    assert first.expected == first.scheduled + timedelta(seconds=first.delay)
    # Later trips have no vehicle yet: theoretical.
    assert not departures[-1].realtime


def test_skipped_stop(timetable: Timetable) -> None:
    """During the tram incident, the trams skipped Ralliement."""
    realtime = parse_trip_updates(load_binary("irigo_trip_updates.pb"))
    theoretical = next_departures(timetable, RALLIEMENT, None, NOW)
    live = next_departures(timetable, RALLIEMENT, realtime, NOW)
    soon = NOW + timedelta(minutes=55)
    assert len([d for d in theoretical if d.expected < soon]) >= 8
    skipped = {d.trip_id for d in theoretical} - {d.trip_id for d in live}
    assert len(skipped) >= 8


def test_alerts() -> None:
    """Alerts in force at the time of the recording."""
    alerts = parse_alerts(load_binary("irigo_alerts.pb"))
    assert len(alerts) == 18
    tram = next(a for a in alerts if a.header.startswith("Incident Tramway"))
    assert tram.active(NOW)
    assert tram.route_ids == {"A", "B", "C"}
    assert tram.effect == "modified_service"
    assert tram.concerns({"C"}, RALLIEMENT)
    assert not tram.concerns({"08"}, ROUAIRIE)
    line_1 = next(a for a in alerts if a.header.startswith("Ligne 1 déviée le 21/12"))
    assert not line_1.active(NOW)
    assert line_1.start_after(NOW) is not None
    assert line_1.url and line_1.url.startswith("https://www.irigo.fr/")
    assert "Trélazé" in line_1.description


def test_invalid_feeds(tmp_path) -> None:
    """A broken file raises a clear error."""
    with pytest.raises(RealtimeError):
        parse_trip_updates(b"<html>Bad gateway</html>")
    broken = tmp_path / "gtfs.zip"
    broken.write_bytes(b"not a zip")
    with pytest.raises(GtfsError):
        parse_gtfs(str(broken))
