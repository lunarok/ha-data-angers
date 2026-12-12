"""Record the Irigo feeds as test fixtures.

    python scripts/record_irigo_fixtures.py

Downloads the GTFS file and the GTFS-RT trip updates and alerts of the Irigo
network, then reduces them to lines 8 and C (stops Rouairie in Beaucouzé and
Ralliement in Angers) and to the services running around the day of the
recording, so the fixtures stay small:

- tests/fixtures/irigo_gtfs.zip
- tests/fixtures/irigo_trip_updates.pb
- tests/fixtures/irigo_alerts.pb (whole feed)

The real-time feeds and the timetable must be recorded together. Then set
IRIGO_RECORDED_AT in tests/conftest.py to the timestamp of the trip updates
(printed at the end). Needs gtfs-realtime-bindings (requirements_test.txt).
"""

from __future__ import annotations

import csv
from datetime import UTC, date, datetime, timedelta
import io
from pathlib import Path
import urllib.request
import zipfile

from google.transit import gtfs_realtime_pb2

GTFS = "https://chouette.enroute.mobi/api/v1/datas/Irigo/gtfs.zip"
TRIP_UPDATES = "https://ara-api.enroute.mobi/irigo/gtfs/trip-updates"
ALERTS = "https://notify.ratpdev.com/api/networks/RD%20ANGERS/alerts/gtfsrt"
USER_AGENT = (
    "HomeAssistant-DataAngers-fixtures (+https://github.com/lunarok/ha-data-angers)"
)
FIXTURES = Path(__file__).parents[1] / "tests" / "fixtures"
ROUTES = {"08", "C"}
WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def download(url: str) -> bytes:
    """GET a feed."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def _rows(archive: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    with archive.open(name) as raw:
        return list(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")))


def _write(out: zipfile.ZipFile, name: str, rows: list[dict[str, str]]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    out.writestr(name, buffer.getvalue())


def reduce_gtfs(payload: bytes, today: date) -> bytes:
    """Lines of ROUTES, services running from yesterday to today + 4 days."""
    days = [today + timedelta(days=n) for n in range(-1, 5)]
    archive = zipfile.ZipFile(io.BytesIO(payload))
    calendar = _rows(archive, "calendar.txt")
    exceptions = _rows(archive, "calendar_dates.txt")

    def active(service: str, day: date) -> bool:
        text = day.strftime("%Y%m%d")
        for row in exceptions:
            if row["service_id"] == service and row["date"] == text:
                return row["exception_type"] == "1"
        return any(
            row["service_id"] == service
            and row["start_date"] <= text <= row["end_date"]
            and row[WEEKDAYS[day.weekday()]] == "1"
            for row in calendar
        )

    trips = [t for t in _rows(archive, "trips.txt") if t["route_id"] in ROUTES]
    services = {
        s for s in {t["service_id"] for t in trips} if any(active(s, d) for d in days)
    }
    trips = [t for t in trips if t["service_id"] in services]
    trip_ids = {t["trip_id"] for t in trips}
    stop_times = [
        r for r in _rows(archive, "stop_times.txt") if r["trip_id"] in trip_ids
    ]
    stop_ids = {r["stop_id"] for r in stop_times}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out:
        for name in ("agency.txt", "feed_info.txt"):
            out.writestr(name, archive.read(name))
        routes = _rows(archive, "routes.txt")
        _write(out, "routes.txt", [r for r in routes if r["route_id"] in ROUTES])
        stops = _rows(archive, "stops.txt")
        _write(out, "stops.txt", [s for s in stops if s["stop_id"] in stop_ids])
        _write(out, "trips.txt", trips)
        _write(out, "stop_times.txt", stop_times)
        _write(
            out, "calendar.txt", [r for r in calendar if r["service_id"] in services]
        )
        _write(
            out,
            "calendar_dates.txt",
            [r for r in exceptions if r["service_id"] in services],
        )
    return buffer.getvalue()


def reduce_trip_updates(payload: bytes) -> tuple[bytes, int]:
    """Trip updates of ROUTES; returns the feed and its timestamp."""
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(payload)
    out = gtfs_realtime_pb2.FeedMessage()
    out.header.CopyFrom(feed.header)
    for entity in feed.entity:
        if entity.trip_update.trip.route_id in ROUTES:
            out.entity.add().CopyFrom(entity)
    return out.SerializeToString(), feed.header.timestamp


def main() -> None:
    """Record the three fixtures."""
    trip_updates, timestamp = reduce_trip_updates(download(TRIP_UPDATES))
    alerts = download(ALERTS)
    today = datetime.fromtimestamp(timestamp, UTC).date()
    gtfs = reduce_gtfs(download(GTFS), today)
    (FIXTURES / "irigo_gtfs.zip").write_bytes(gtfs)
    (FIXTURES / "irigo_trip_updates.pb").write_bytes(trip_updates)
    (FIXTURES / "irigo_alerts.pb").write_bytes(alerts)
    print(f"Recorded at {timestamp} ({datetime.fromtimestamp(timestamp, UTC)})")


if __name__ == "__main__":
    main()
