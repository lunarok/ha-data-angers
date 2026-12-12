"""Irigo public transport: GTFS cache and real-time coordinator."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import DataAngersClient, DataAngersError
from .const import (
    CONF_KIND,
    CONF_LINES,
    CONF_STOP_IDS,
    CONF_STOP_NAME,
    CONF_UID,
    DOMAIN,
    FEED_ALERTS,
    FEED_GTFS,
    FEED_TRIP_UPDATES,
    GTFS_TIMEOUT,
    IRIGO_FEEDS,
    KIND_STOP,
    LINE_DEPARTURES,
    STOP_DEPARTURES,
    SUBENTRY_DEVICE,
    UPCOMING_ALERT_DAYS,
)
from .irigo import (
    Alert,
    Departure,
    GtfsError,
    Line,
    RealtimeError,
    StopArea,
    Timetable,
    TripUpdates,
    next_departures,
    parse_alerts,
    parse_gtfs,
    parse_trip_updates,
)

if TYPE_CHECKING:
    from . import DataAngersConfigEntry

_LOGGER = logging.getLogger(__name__)

REALTIME_INTERVAL = timedelta(seconds=60)
# The GTFS file is checked (ETag / Last-Modified) once a day.
GTFS_CHECK_INTERVAL = timedelta(hours=24)
_GTFS_FILE = "irigo_gtfs.zip"
_GTFS_META = "irigo_gtfs.json"


class GtfsStore:
    """The Irigo GTFS file, cached in .storage and shared by all entries."""

    def __init__(self, hass: HomeAssistant, client: DataAngersClient) -> None:
        """Initialise the store."""
        self._hass = hass
        self._client = client
        self._folder = Path(hass.config.path(".storage", DOMAIN))
        self._lock = asyncio.Lock()
        self._feeds: dict[str, str] | None = None
        self._meta: dict[str, Any] | None = None
        self._timetable: Timetable | None = None
        self._followed: frozenset[str] = frozenset()
        self._parsed_version: str | None = None

    @property
    def followed(self) -> frozenset[str]:
        """Stop points whose departures are loaded."""
        return self._followed

    @property
    def meta(self) -> dict[str, Any]:
        """ETag, Last-Modified and dates of the cached file."""
        return dict(self._meta or {})

    async def async_feeds(self) -> dict[str, str]:
        """Addresses of the feeds, read once from data.angers.fr."""
        if self._feeds is None:
            try:
                self._feeds = await self._client.async_irigo_feeds()
            except DataAngersError as err:
                _LOGGER.warning("Irigo feeds not listed by the portal (%s)", err)
                return dict(IRIGO_FEEDS)
        return self._feeds

    async def async_timetable(self, followed: set[str] | frozenset[str]) -> Timetable:
        """The timetable, with the departures of the followed stop points."""
        async with self._lock:
            await self._async_refresh_file()
            version = str((self._meta or {}).get("downloaded"))
            if (
                self._timetable is None
                or version != self._parsed_version
                or not set(followed) <= self._followed
            ):
                wanted = frozenset(followed) | (
                    self._followed if version == self._parsed_version else frozenset()
                )
                path = str(self._folder / _GTFS_FILE)
                try:
                    self._timetable = await self._hass.async_add_executor_job(
                        parse_gtfs, path, wanted
                    )
                except GtfsError as err:
                    # A damaged file: download it again next time.
                    self._meta = None
                    raise UpdateFailed(f"Unreadable Irigo GTFS file: {err}") from err
                self._followed = wanted
                self._parsed_version = version
            return self._timetable

    async def _async_refresh_file(self) -> None:
        path = self._folder / _GTFS_FILE
        if self._meta is None:
            self._meta = await self._hass.async_add_executor_job(self._read_meta)
        now = dt_util.utcnow()
        checked = _parse_time(self._meta.get("checked")) if self._meta else None
        present = await self._hass.async_add_executor_job(path.exists)
        if present and checked and now - checked < GTFS_CHECK_INTERVAL:
            return
        headers = {}
        if present and self._meta:
            if self._meta.get("etag"):
                headers["If-None-Match"] = self._meta["etag"]
            if self._meta.get("last_modified"):
                headers["If-Modified-Since"] = self._meta["last_modified"]
        url = (await self.async_feeds())[FEED_GTFS]
        try:
            status, body, response_headers = await self._client.async_download(
                url, timeout=GTFS_TIMEOUT, headers=headers
            )
        except DataAngersError as err:
            if present:
                _LOGGER.warning("Irigo GTFS not refreshed, cached file kept: %s", err)
                return
            raise UpdateFailed(f"Error downloading the Irigo GTFS: {err}") from err
        meta = dict(self._meta or {})
        meta["checked"] = now.isoformat()
        if status != 304:
            meta.update(
                etag=response_headers.get("ETag"),
                last_modified=response_headers.get("Last-Modified"),
                downloaded=now.isoformat(),
                size=len(body),
            )
            await self._hass.async_add_executor_job(self._write_file, body)
        self._meta = meta
        await self._hass.async_add_executor_job(self._write_meta, meta)

    def _read_meta(self) -> dict[str, Any]:
        try:
            return json.loads((self._folder / _GTFS_META).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _write_meta(self, meta: dict[str, Any]) -> None:
        self._folder.mkdir(parents=True, exist_ok=True)
        (self._folder / _GTFS_META).write_text(json.dumps(meta), encoding="utf-8")

    def _write_file(self, body: bytes) -> None:
        self._folder.mkdir(parents=True, exist_ok=True)
        temporary = self._folder / f"{_GTFS_FILE}.tmp"
        temporary.write_bytes(body)
        temporary.replace(self._folder / _GTFS_FILE)


def gtfs_store(hass: HomeAssistant, client: DataAngersClient) -> GtfsStore:
    """The store shared by all the entries."""
    stores: dict[str, Any] = hass.data.setdefault(DOMAIN, {})
    if "gtfs" not in stores:
        stores["gtfs"] = GtfsStore(hass, client)
    return stores["gtfs"]


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


@dataclass
class StopData:
    """Departures and disruptions at a followed stop."""

    area: StopArea | None
    lines: list[Line]
    # line key -> next departures of that line and direction
    by_line: dict[str, list[Departure]] = field(default_factory=dict)
    # next departures of all the followed lines
    departures: list[Departure] = field(default_factory=list)
    alerts: list[Alert] = field(default_factory=list)
    upcoming_alerts: list[Alert] = field(default_factory=list)


@dataclass
class TransportData:
    """State of the Irigo module."""

    timetable: Timetable
    stops: dict[str, StopData]
    realtime: bool
    realtime_updated: datetime | None


def stop_subentries(entry: DataAngersConfigEntry) -> dict[str, ConfigSubentry]:
    """The followed stops of an entry."""
    return {
        subentry_id: subentry
        for subentry_id, subentry in entry.subentries.items()
        if subentry.subentry_type == SUBENTRY_DEVICE
        and subentry.data.get(CONF_KIND) == KIND_STOP
    }


def stop_uid(subentry: ConfigSubentry) -> str:
    """Stable key of a stop in unique ids (its subentry id in 0.4.x)."""
    return subentry.data.get(CONF_UID) or subentry.subentry_id


class TransportCoordinator(DataUpdateCoordinator[TransportData]):
    """Next departures at the followed stops, refreshed every minute."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
    ) -> None:
        """Initialise the coordinator."""
        self._stops = stop_subentries(entry)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} transport",
            # Nothing to poll while no stop is followed.
            update_interval=REALTIME_INTERVAL if self._stops else None,
        )
        self._client = client
        self._store = gtfs_store(hass, client)
        self._realtime_failed = False

    @property
    def gtfs_meta(self) -> dict[str, Any]:
        """ETag and dates of the cached GTFS file."""
        return self._store.meta

    @property
    def stops(self) -> dict[str, ConfigSubentry]:
        """Followed stops, by subentry id."""
        return self._stops

    async def _async_update_data(self) -> TransportData:
        followed = {
            stop_id
            for subentry in self._stops.values()
            for stop_id in subentry.data.get(CONF_STOP_IDS, [])
        }
        timetable = await self._store.async_timetable(followed)
        # Stops are found by name: their stop points may change with a new
        # timetable, then their departures are read again.
        current = {
            stop_id
            for subentry in self._stops.values()
            if (area := timetable.stop_area(subentry.data[CONF_STOP_NAME]))
            for stop_id in area.stop_ids
        }
        if not current <= self._store.followed:
            timetable = await self._store.async_timetable(followed | current)
        trip_updates, alerts = await self._async_realtime()
        now = dt_util.utcnow()
        stops = {
            subentry_id: self._stop_data(timetable, subentry, trip_updates, alerts, now)
            for subentry_id, subentry in self._stops.items()
        }
        return TransportData(
            timetable=timetable,
            stops=stops,
            realtime=trip_updates is not None,
            realtime_updated=trip_updates.timestamp if trip_updates else None,
        )

    async def _async_realtime(self) -> tuple[TripUpdates | None, list[Alert]]:
        """Real-time feeds; the theoretical times are used when they fail."""
        feeds = await self._store.async_feeds()
        try:
            _, payload, _ = await self._client.async_download(feeds[FEED_TRIP_UPDATES])
            trip_updates = await self.hass.async_add_executor_job(
                parse_trip_updates, payload
            )
            _, payload, _ = await self._client.async_download(feeds[FEED_ALERTS])
            alerts = await self.hass.async_add_executor_job(parse_alerts, payload)
        except (DataAngersError, RealtimeError) as err:
            if not self._realtime_failed:
                _LOGGER.warning("Irigo real time unavailable, timetable used: %s", err)
                self._realtime_failed = True
            previous = self.data.stops if self.data else {}
            kept = {
                a
                for stop in previous.values()
                for a in stop.alerts + stop.upcoming_alerts
            }
            return None, list(kept)
        if self._realtime_failed:
            _LOGGER.info("Irigo real time available again")
            self._realtime_failed = False
        return trip_updates, alerts

    def _stop_data(
        self,
        timetable: Timetable,
        subentry: ConfigSubentry,
        trip_updates: TripUpdates | None,
        alerts: list[Alert],
        now: datetime,
    ) -> StopData:
        name = subentry.data[CONF_STOP_NAME]
        area = timetable.stop_area(name)
        issue_id = f"stop_not_found_{subentry.subentry_id}"
        if area is None:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="stop_not_found",
                translation_placeholders={"stop": name},
            )
            return StopData(area=None, lines=[])
        ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        all_lines = timetable.lines(area.stop_ids)
        chosen = set(subentry.data.get(CONF_LINES) or [])
        lines = [line for line in all_lines if not chosen or line.key in chosen]
        keys = {line.key for line in lines}
        departures = next_departures(
            timetable, area.stop_ids, trip_updates, now, lines=keys
        )
        by_line: dict[str, list[Departure]] = {key: [] for key in keys}
        for departure in departures:
            found = by_line.get(departure.line_key)
            if found is None:
                # Added trip without a direction: its line, any direction.
                found = next(
                    (
                        v
                        for k, v in by_line.items()
                        if k.startswith(f"{departure.route_id}_")
                    ),
                    None,
                )
            if found is not None and len(found) < LINE_DEPARTURES:
                found.append(departure)
        routes = {line.route_id for line in lines}
        concerned = [a for a in alerts if a.concerns(routes, area.stop_ids)]
        soon = now + timedelta(days=UPCOMING_ALERT_DAYS)
        return StopData(
            area=area,
            lines=lines,
            by_line=by_line,
            departures=departures[:STOP_DEPARTURES],
            alerts=[a for a in concerned if a.active(now)],
            upcoming_alerts=[
                a
                for a in concerned
                if not a.active(now) and (start := a.start_after(now)) and start < soon
            ],
        )
