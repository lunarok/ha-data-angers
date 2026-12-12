"""Irigo public transport: GTFS timetable, GTFS-RT trip updates and alerts.

Pure functions and data classes, without Home Assistant, so they can be tested
on recorded feeds. The timetable is read from the GTFS zip file in one pass
over stop_times.txt, keeping only the rows of the stops that are followed: the
whole network is never held in memory.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
import csv
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
import io
import math
from typing import IO
import unicodedata
import zipfile
from zoneinfo import ZoneInfo

from google.protobuf.message import DecodeError
from google.transit import gtfs_realtime_pb2

# Time zone of the network (agency_timezone of the feed).
DEFAULT_TIME_ZONE = "Europe/Paris"
# A real-time time this far from the scheduled one belongs to another day.
_MATCH_WINDOW = 2 * 3600
# pickup_type: 1 means "no pickup" (drop off only).
_NO_PICKUP = "1"
# Language preferred in the alert texts.
_LANGUAGES = ("fr", "", "en")
# GTFS route_type of a tram.
ROUTE_TYPE_TRAM = 0


class GtfsError(Exception):
    """The GTFS file is missing or unreadable."""


class RealtimeError(ValueError):
    """A GTFS-RT feed could not be decoded."""


def _feed(payload: bytes) -> gtfs_realtime_pb2.FeedMessage:
    feed = gtfs_realtime_pb2.FeedMessage()
    try:
        feed.ParseFromString(payload)
    except DecodeError as err:
        raise RealtimeError(f"Invalid GTFS-RT feed: {err}") from err
    return feed


@dataclass(frozen=True, slots=True)
class Route:
    """A line of the network."""

    route_id: str
    short_name: str
    long_name: str
    route_type: int
    color: str | None
    text_color: str | None

    @property
    def is_tram(self) -> bool:
        """Whether the line is a tram line."""
        return self.route_type == ROUTE_TYPE_TRAM


@dataclass(frozen=True, slots=True)
class Stop:
    """A stop point (one per direction on the Irigo network)."""

    stop_id: str
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True, slots=True)
class Trip:
    """A trip of the timetable."""

    route_id: str
    service_id: str
    headsign: str
    direction_id: int


@dataclass(frozen=True, slots=True)
class StopArea:
    """Stop points sharing a name: what a traveller calls a stop."""

    name: str
    stop_ids: tuple[str, ...]
    latitude: float
    longitude: float

    def distance(self, latitude: float, longitude: float) -> float:
        """Distance in metres to a point (equirectangular approximation)."""
        x = math.radians(longitude - self.longitude) * math.cos(
            math.radians((latitude + self.latitude) / 2)
        )
        y = math.radians(latitude - self.latitude)
        return 6_371_000 * math.hypot(x, y)


@dataclass(frozen=True, slots=True)
class Line:
    """A line in one direction at a stop."""

    route_id: str
    direction_id: int
    # Destinations, most frequent first.
    headsigns: tuple[str, ...]

    @property
    def key(self) -> str:
        """Identifier, e.g. "01_0"."""
        return line_key(self.route_id, self.direction_id)

    @property
    def destination(self) -> str:
        """Main destination."""
        return self.headsigns[0] if self.headsigns else ""


def line_key(route_id: str, direction_id: int | None) -> str:
    """Identifier of a line in one direction."""
    return f"{route_id}_{direction_id if direction_id is not None else ''}"


@dataclass
class Timetable:
    """The theoretical timetable (GTFS), restricted to the followed stops."""

    routes: dict[str, Route]
    stops: dict[str, Stop]
    trips: dict[str, Trip]
    time_zone: str = DEFAULT_TIME_ZONE
    feed_end: date | None = None
    # service_id -> (weekdays Monday first, start, end)
    calendar: dict[str, tuple[tuple[bool, ...], date, date]] = field(
        default_factory=dict
    )
    # (service_id, date) -> True (added) / False (removed)
    exceptions: dict[tuple[str, date], bool] = field(default_factory=dict)
    # stop_id -> {(route_id, direction_id, headsign): number of trips}
    lines_at: dict[str, Counter[tuple[str, int, str]]] = field(default_factory=dict)
    # stop_id -> [(trip_id, seconds after noon minus 12 h)], followed stops only
    departures: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    _active: dict[date, frozenset[str]] = field(default_factory=dict, repr=False)
    _areas: list[StopArea] | None = field(default=None, repr=False)

    @property
    def tz(self) -> ZoneInfo:
        """Time zone of the network."""
        return ZoneInfo(self.time_zone)

    # Stops -----------------------------------------------------------------

    def stop_areas(self) -> list[StopArea]:
        """All the stops served by a line, grouped by name."""
        if self._areas is not None:
            return self._areas
        groups: dict[str, list[Stop]] = defaultdict(list)
        for stop in self.stops.values():
            groups[stop.name].append(stop)
        self._areas = [
            StopArea(
                name=name,
                stop_ids=tuple(sorted(s.stop_id for s in stops)),
                latitude=sum(s.latitude for s in stops) / len(stops),
                longitude=sum(s.longitude for s in stops) / len(stops),
            )
            for name, stops in sorted(groups.items())
            if any(s.stop_id in self.lines_at for s in stops)
        ]
        return self._areas

    def stop_area(self, name: str) -> StopArea | None:
        """The stop of that name, if it still exists."""
        return next((a for a in self.stop_areas() if a.name == name), None)

    def search(self, text: str) -> list[StopArea]:
        """Stops whose name contains the text (accents and case ignored)."""
        wanted = fold(text)
        return [a for a in self.stop_areas() if wanted in fold(a.name)]

    def nearest(
        self, latitude: float, longitude: float, count: int
    ) -> list[tuple[StopArea, float]]:
        """The closest stops to a point, with their distance in metres."""
        areas = [(a, a.distance(latitude, longitude)) for a in self.stop_areas()]
        return sorted(areas, key=lambda item: item[1])[:count]

    def lines(self, stop_ids: Iterable[str]) -> list[Line]:
        """Lines and directions serving stop points, in network order."""
        headsigns: dict[tuple[str, int], Counter[str]] = defaultdict(Counter)
        for stop_id in stop_ids:
            for (route_id, direction, headsign), count in self.lines_at.get(
                stop_id, Counter()
            ).items():
                headsigns[(route_id, direction)][headsign] += count
        lines = [
            Line(route_id, direction, tuple(h for h, _ in counts.most_common()))
            for (route_id, direction), counts in headsigns.items()
        ]
        return sorted(
            lines, key=lambda line: (self.route_order(line.route_id), line.direction_id)
        )

    def route_order(self, route_id: str) -> tuple[int, int, str]:
        """Trams first, then lines by number."""
        route = self.routes.get(route_id)
        name = route.short_name if route else route_id
        tram = 0 if route and route.is_tram else 1
        return (tram, int(name) if name.isdigit() else 10_000, name)

    # Services --------------------------------------------------------------

    def active_services(self, day: date) -> frozenset[str]:
        """Services running on a day."""
        if day not in self._active:
            weekday = day.weekday()
            active = {
                service
                for service, (days, start, end) in self.calendar.items()
                if start <= day <= end and days[weekday]
            }
            for (service, when), added in self.exceptions.items():
                if when != day:
                    continue
                if added:
                    active.add(service)
                else:
                    active.discard(service)
            self._active[day] = frozenset(active)
        return self._active[day]

    def service_start(self, day: date) -> datetime:
        """Origin of the GTFS times of a day: noon minus 12 hours."""
        return datetime.combine(day, time(12), self.tz) - timedelta(hours=12)


# Real time ---------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class StopTimeUpdate:
    """A real-time time at a stop."""

    time: int | None
    skipped: bool


@dataclass
class TripUpdates:
    """GTFS-RT trip updates, indexed by trip and stop."""

    timestamp: datetime | None = None
    updates: dict[tuple[str, str], list[StopTimeUpdate]] = field(default_factory=dict)
    # Trips with a vehicle on the road.
    tracked: set[str] = field(default_factory=set)
    # trip_id -> (route_id, direction_id) as given in the feed
    trips: dict[str, tuple[str, int | None]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Alert:
    """A disruption announced by the network (GTFS-RT service alert)."""

    alert_id: str
    header: str
    description: str
    url: str | None
    cause: str
    effect: str
    periods: tuple[tuple[datetime | None, datetime | None], ...]
    route_ids: frozenset[str]
    stop_ids: frozenset[str]
    network_wide: bool

    def active(self, now: datetime) -> bool:
        """Whether the alert is in force now."""
        if not self.periods:
            return True
        return any(
            (start is None or start <= now) and (end is None or now < end)
            for start, end in self.periods
        )

    def start_after(self, now: datetime) -> datetime | None:
        """Start of the next period, if the alert starts later."""
        starts = [s for s, _ in self.periods if s is not None and s > now]
        return min(starts) if starts else None

    def concerns(self, route_ids: Iterable[str], stop_ids: Iterable[str]) -> bool:
        """Whether the alert concerns these lines or stop points."""
        return (
            self.network_wide
            or not self.route_ids.isdisjoint(route_ids)
            or not self.stop_ids.isdisjoint(stop_ids)
        )


@dataclass(frozen=True, slots=True)
class Departure:
    """A departure from a stop."""

    route_id: str
    direction_id: int | None
    headsign: str | None
    stop_id: str
    trip_id: str
    scheduled: datetime | None
    expected: datetime
    realtime: bool

    @property
    def delay(self) -> int | None:
        """Delay in seconds (negative when early), if the schedule is known."""
        if self.scheduled is None:
            return None
        return int((self.expected - self.scheduled).total_seconds())

    @property
    def line_key(self) -> str:
        """Identifier of the line and direction."""
        return line_key(self.route_id, self.direction_id)


# Parsing -------------------------------------------------------------------


def fold(text: str) -> str:
    """Lower case without accents, for searching."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _rows(archive: zipfile.ZipFile, name: str) -> Iterator[dict[str, str]]:
    try:
        raw: IO[bytes] = archive.open(name)
    except KeyError:
        return
    with raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
        yield from csv.DictReader(text)


def _seconds(value: str) -> int | None:
    try:
        hours, minutes, seconds = (int(part) for part in value.strip().split(":"))
    except ValueError:
        return None
    return hours * 3600 + minutes * 60 + seconds


def _date(value: str) -> date:
    return datetime.strptime(value.strip(), "%Y%m%d").date()


def _int(value: str | None, default: int = 0) -> int:
    try:
        return int(value or default)
    except ValueError:
        return default


def parse_gtfs(path: str, followed: Iterable[str] = ()) -> Timetable:
    """Read a GTFS zip file; keep the departures of the followed stop points.

    Blocking: run it in an executor.
    """
    wanted = set(followed)
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as err:
        raise GtfsError(f"Cannot open the GTFS file: {err}") from err
    with archive:
        time_zone = DEFAULT_TIME_ZONE
        for row in _rows(archive, "agency.txt"):
            time_zone = row.get("agency_timezone") or time_zone
            break
        feed_end = None
        for row in _rows(archive, "feed_info.txt"):
            if row.get("feed_end_date"):
                feed_end = _date(row["feed_end_date"])
            break
        routes = {
            row["route_id"]: Route(
                route_id=row["route_id"],
                short_name=row.get("route_short_name") or row["route_id"],
                long_name=row.get("route_long_name") or "",
                route_type=_int(row.get("route_type"), 3),
                color=f"#{row['route_color']}" if row.get("route_color") else None,
                text_color=(
                    f"#{row['route_text_color']}"
                    if row.get("route_text_color")
                    else None
                ),
            )
            for row in _rows(archive, "routes.txt")
        }
        stops = {
            row["stop_id"]: Stop(
                stop_id=row["stop_id"],
                name=row.get("stop_name") or row["stop_id"],
                latitude=float(row.get("stop_lat") or 0),
                longitude=float(row.get("stop_lon") or 0),
            )
            for row in _rows(archive, "stops.txt")
            if _int(row.get("location_type")) == 0
        }
        trips = {
            row["trip_id"]: Trip(
                route_id=row["route_id"],
                service_id=row["service_id"],
                headsign=row.get("trip_headsign") or "",
                direction_id=_int(row.get("direction_id")),
            )
            for row in _rows(archive, "trips.txt")
        }
        calendar = {
            row["service_id"]: (
                tuple(
                    row.get(day) == "1"
                    for day in (
                        "monday",
                        "tuesday",
                        "wednesday",
                        "thursday",
                        "friday",
                        "saturday",
                        "sunday",
                    )
                ),
                _date(row["start_date"]),
                _date(row["end_date"]),
            )
            for row in _rows(archive, "calendar.txt")
        }
        exceptions = {
            (row["service_id"], _date(row["date"])): row.get("exception_type") == "1"
            for row in _rows(archive, "calendar_dates.txt")
        }
        lines_at: dict[str, Counter[tuple[str, int, str]]] = defaultdict(Counter)
        # trip_id -> (stop_sequence, stop_id) of its last stop
        last_stop: dict[str, tuple[int, str]] = {}
        kept: list[tuple[str, str, int, int]] = []
        for row in _rows(archive, "stop_times.txt"):
            trip_id = row["trip_id"]
            trip = trips.get(trip_id)
            if trip is None:
                continue
            sequence = _int(row.get("stop_sequence"))
            stop_id = row["stop_id"]
            if sequence >= last_stop.get(trip_id, (-1, ""))[0]:
                last_stop[trip_id] = (sequence, stop_id)
            if row.get("pickup_type") == _NO_PICKUP:
                continue
            lines_at[stop_id][(trip.route_id, trip.direction_id, trip.headsign)] += 1
            if stop_id in wanted:
                seconds = _seconds(
                    row.get("departure_time") or row.get("arrival_time") or ""
                )
                if seconds is not None:
                    kept.append((stop_id, trip_id, sequence, seconds))
    # The last stop of a trip is an arrival only: no departure there.
    departures: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for stop_id, trip_id, sequence, seconds in kept:
        if sequence < last_stop[trip_id][0]:
            departures[stop_id].append((trip_id, seconds))
    for rows in departures.values():
        rows.sort(key=lambda item: item[1])
    for trip_id, (_, stop_id) in last_stop.items():
        trip = trips[trip_id]
        counts = lines_at.get(stop_id)
        key = (trip.route_id, trip.direction_id, trip.headsign)
        if counts and counts[key] > 0:
            counts[key] -= 1
            if not counts[key]:
                del counts[key]
    return Timetable(
        routes=routes,
        stops=stops,
        trips=trips,
        time_zone=time_zone,
        feed_end=feed_end,
        calendar=calendar,
        exceptions=exceptions,
        lines_at={stop: counts for stop, counts in lines_at.items() if counts},
        departures=dict(departures),
    )


def _text(translated: gtfs_realtime_pb2.TranslatedString) -> str:
    by_language = {t.language: t.text for t in translated.translation}
    for language in _LANGUAGES:
        if language in by_language:
            return by_language[language].strip()
    return next(iter(by_language.values()), "").strip()


def _enum_name(enum: object, value: int) -> str:
    return enum.Name(value).lower()  # type: ignore[attr-defined]


def _timestamp(value: int) -> datetime | None:
    return datetime.fromtimestamp(value, UTC) if value else None


def parse_trip_updates(payload: bytes) -> TripUpdates:
    """Decode a GTFS-RT feed of trip updates."""
    feed = _feed(payload)
    result = TripUpdates(timestamp=_timestamp(feed.header.timestamp))
    skipped = gtfs_realtime_pb2.TripUpdate.StopTimeUpdate.SKIPPED
    for entity in feed.entity:
        if not entity.HasField("trip_update"):
            continue
        update = entity.trip_update
        trip_id = update.trip.trip_id
        if not trip_id:
            continue
        result.trips[trip_id] = (
            update.trip.route_id,
            update.trip.direction_id if update.trip.HasField("direction_id") else None,
        )
        if update.HasField("vehicle"):
            result.tracked.add(trip_id)
        for stop_time in update.stop_time_update:
            moment = stop_time.departure.time or stop_time.arrival.time or None
            result.updates.setdefault((trip_id, stop_time.stop_id), []).append(
                StopTimeUpdate(
                    time=moment, skipped=stop_time.schedule_relationship == skipped
                )
            )
    return result


def parse_alerts(payload: bytes) -> list[Alert]:
    """Decode a GTFS-RT feed of service alerts."""
    feed = _feed(payload)
    alerts = []
    for entity in feed.entity:
        if not entity.HasField("alert"):
            continue
        alert = entity.alert
        routes = {e.route_id for e in alert.informed_entity if e.route_id}
        stops = {e.stop_id for e in alert.informed_entity if e.stop_id}
        alerts.append(
            Alert(
                alert_id=entity.id,
                header=_text(alert.header_text),
                description=_text(alert.description_text),
                url=_text(alert.url) or None,
                cause=_enum_name(gtfs_realtime_pb2.Alert.Cause, alert.cause),
                effect=_enum_name(gtfs_realtime_pb2.Alert.Effect, alert.effect),
                periods=tuple(
                    (_timestamp(p.start), _timestamp(p.end))
                    for p in alert.active_period
                ),
                route_ids=frozenset(routes),
                stop_ids=frozenset(stops),
                network_wide=not routes and not stops,
            )
        )
    return alerts


# Departures ----------------------------------------------------------------


def next_departures(
    timetable: Timetable,
    stop_ids: Iterable[str],
    realtime: TripUpdates | None,
    now: datetime,
    *,
    lines: set[str] | None = None,
    horizon: timedelta = timedelta(days=4),
) -> list[Departure]:
    """Departures from stop points between now and now + horizon.

    The theoretical times come from the timetable; a real-time time replaces
    the theoretical one when the feed has one for the same trip and stop (on
    the same day, within 2 hours). Stops skipped by the trip are left out.
    """
    stop_ids = set(stop_ids)
    updates = realtime.updates if realtime else {}
    tracked = realtime.tracked if realtime else set()
    start = now - timedelta(minutes=1)
    end = now + horizon
    local_now = now.astimezone(timetable.tz)
    result: list[Departure] = []
    matched: set[tuple[str, str, int]] = set()
    # GTFS times may go past 24:00: the service of the day before still runs.
    first = local_now.date() - timedelta(days=1)
    days = [first + timedelta(days=n) for n in range(horizon.days + 2)]
    for stop_id in stop_ids:
        rows = timetable.departures.get(stop_id, [])
        for day in days:
            active = timetable.active_services(day)
            origin = timetable.service_start(day)
            for trip_id, seconds in rows:
                trip = timetable.trips[trip_id]
                if trip.service_id not in active:
                    continue
                if (
                    lines is not None
                    and line_key(trip.route_id, trip.direction_id) not in lines
                ):
                    continue
                scheduled = origin + timedelta(seconds=seconds)
                expected = scheduled
                live = False
                update = _closest(updates.get((trip_id, stop_id), ()), scheduled)
                if update is not None:
                    matched.add((trip_id, stop_id, update.time or 0))
                    if update.skipped:
                        continue
                    if update.time:
                        expected = datetime.fromtimestamp(update.time, UTC).astimezone(
                            timetable.tz
                        )
                    live = trip_id in tracked or expected != scheduled
                if not start <= expected <= end:
                    continue
                result.append(
                    Departure(
                        route_id=trip.route_id,
                        direction_id=trip.direction_id,
                        headsign=trip.headsign or None,
                        stop_id=stop_id,
                        trip_id=trip_id,
                        scheduled=scheduled,
                        expected=expected,
                        realtime=live,
                    )
                )
    # Trips only known in real time (added trips).
    if realtime:
        for (trip_id, stop_id), stop_updates in updates.items():
            if stop_id not in stop_ids or trip_id in timetable.trips:
                continue
            route_id, direction = realtime.trips.get(trip_id, ("", None))
            if lines is not None and not any(
                key.startswith(f"{route_id}_")
                and (direction is None or key == line_key(route_id, direction))
                for key in lines
            ):
                continue
            for update in stop_updates:
                if update.skipped or not update.time:
                    continue
                expected = datetime.fromtimestamp(update.time, UTC).astimezone(
                    timetable.tz
                )
                if start <= expected <= end:
                    result.append(
                        Departure(
                            route_id=route_id,
                            direction_id=direction,
                            headsign=None,
                            stop_id=stop_id,
                            trip_id=trip_id,
                            scheduled=None,
                            expected=expected,
                            realtime=True,
                        )
                    )
    result.sort(key=lambda d: (d.expected, timetable.route_order(d.route_id)))
    return result


def _closest(
    updates: Iterable[StopTimeUpdate], scheduled: datetime
) -> StopTimeUpdate | None:
    reference = scheduled.timestamp()
    best: StopTimeUpdate | None = None
    best_gap = _MATCH_WINDOW
    for update in updates:
        if update.time is None:
            # A skipped stop without a time: it applies to the next run.
            if update.skipped and best is None:
                best = update
            continue
        gap = abs(update.time - reference)
        if gap < best_gap:
            best, best_gap = update, gap
    return best
