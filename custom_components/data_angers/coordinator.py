"""Data update coordinators of the Data Angers modules."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
import logging
import math
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.event import (
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    Address,
    AirForecast,
    AtmoDataAuthError,
    AtmoDataClient,
    Collection,
    DataAngersClient,
    DataAngersError,
    OpeningSlot,
    PollenForecast,
    PollenSpecies,
    PollutionEpisode,
    RecyclingCentre,
    Sector,
)
from .const import (
    AIR_DAYS,
    CATEGORY_DROP_OFF,
    CATEGORY_HOUSEHOLD,
    CATEGORY_RECYCLING,
    COLLECTION_DAYS,
    DATASET_AIR_QUALITY,
    DATASET_POLLINARIUM,
    DOMAIN,
    EPISODE_RANK,
    NEAREST_CENTRE,
    OPENING_DAYS,
)

if TYPE_CHECKING:
    from . import DataAngersConfigEntry

_LOGGER = logging.getLogger(__name__)

COLLECTION_INTERVAL = timedelta(hours=6)
RECYCLING_INTERVAL = timedelta(hours=24)
AIR_INTERVAL = timedelta(hours=1)
POLLEN_INTERVAL = timedelta(hours=3)

_CATEGORY_ORDER = {CATEGORY_HOUSEHOLD: 0, CATEGORY_RECYCLING: 1}


@dataclass
class CollectionData:
    """Collection days of an address, merged by category."""

    sectors: list[Sector]
    days: dict[str, list[Collection]] = field(default_factory=dict)

    @property
    def categories(self) -> list[str]:
        """Categories with a door-to-door collection, OM and TRI first."""
        return sorted(self.days, key=lambda c: (_CATEGORY_ORDER.get(c, 9), c))

    def upcoming(self, category: str, today: date) -> list[Collection]:
        """Collections of a category from today on."""
        return [c for c in self.days.get(category, []) if c.day >= today]

    def on(self, category: str, day: date) -> bool:
        """Whether a category is collected on a day."""
        return any(c.day == day for c in self.days.get(category, []))


class CollectionCoordinator(DataUpdateCoordinator[CollectionData]):
    """Fetch the collection sectors and calendar of the address."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
        address: Address,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} collections",
            update_interval=COLLECTION_INTERVAL,
        )
        self._client = client
        self._address = address

    async def _async_update_data(self) -> CollectionData:
        # Sectors are looked up again on each refresh, so a change of the
        # collection rounds is picked up without reconfiguring.
        today = dt_util.now().date()
        try:
            sectors = await self._client.async_sectors(self._address)
            collected = [s for s in sectors if s.category != CATEGORY_DROP_OFF]
            collections = await self._client.async_collections(
                [s.sector_id for s in collected],
                today,
                today + timedelta(days=COLLECTION_DAYS),
            )
        except DataAngersError as err:
            raise UpdateFailed(
                f"Error fetching the collection calendar: {err}"
            ) from err
        category_of = {s.sector_id: s.category for s in collected}
        data = CollectionData(sectors=sectors)
        for category in category_of.values():
            data.days.setdefault(category, [])
        seen: set[tuple[str, date]] = set()
        for collection in sorted(collections, key=lambda c: c.day):
            category = category_of.get(collection.sector_id)
            if category is None or (category, collection.day) in seen:
                continue
            seen.add((category, collection.day))
            data.days[category].append(collection)
        return data

    @callback
    def async_start_midnight_refresh(self) -> None:
        """Update the states just after midnight ("today", "tomorrow")."""
        self.config_entry.async_on_unload(
            async_track_time_change(
                self.hass,
                self._async_tick,
                hour=0,
                minute=0,
                second=1,
            )
        )

    @callback
    def _async_tick(self, _now: datetime) -> None:
        self.async_update_listeners()


@dataclass
class RecyclingData:
    """A recycling centre and its next opening slots."""

    centre: RecyclingCentre
    slots: list[OpeningSlot]

    def _periods(self) -> list[tuple[datetime, datetime]]:
        tz = dt_util.get_default_time_zone()
        return [
            (
                datetime.combine(slot.day, slot.start, tz),
                datetime.combine(slot.day, slot.end, tz),
            )
            for slot in self.slots
        ]

    def is_open(self, now: datetime) -> bool:
        """Whether the centre is open at a time."""
        return any(start <= now < end for start, end in self._periods())

    def next_change(self, now: datetime) -> datetime | None:
        """Next opening if closed, next closing if open (None if unknown)."""
        for start, end in self._periods():
            if start <= now < end:
                return end
            if now < start:
                return start
        return None

    def hours_on(self, day: date) -> list[str]:
        """Opening slots of a day, e.g. ["09:00-12:00", "14:00-17:00"]."""
        return [
            f"{slot.start:%H:%M}-{slot.end:%H:%M}"
            for slot in self.slots
            if slot.day == day
        ]


def nearest_centre(
    centres: list[RecyclingCentre], latitude: float, longitude: float
) -> RecyclingCentre | None:
    """The centre closest to a point (great-circle distance)."""

    def distance(centre: RecyclingCentre) -> float:
        lat1, lat2 = math.radians(latitude), math.radians(centre.latitude)
        dlat = lat2 - lat1
        dlon = math.radians(centre.longitude - longitude)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        )
        return 2 * math.asin(math.sqrt(a))

    return min(centres, key=distance, default=None)


class RecyclingCoordinator(DataUpdateCoordinator[RecyclingData]):
    """Fetch the opening hours of the chosen (or nearest) recycling centre."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
        address: Address,
        centre: str,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} recycling centre",
            update_interval=RECYCLING_INTERVAL,
        )
        self._client = client
        self._address = address
        self._centre = centre

    async def _async_update_data(self) -> RecyclingData:
        today = dt_util.now().date()
        try:
            centres = await self._client.async_recycling_centres()
            if self._centre == NEAREST_CENTRE:
                centre = nearest_centre(
                    centres, self._address.latitude, self._address.longitude
                )
            else:
                centre = next((c for c in centres if c.name == self._centre), None)
            if centre is None:
                raise UpdateFailed(f"Recycling centre not found: {self._centre}")
            slots = await self._client.async_opening_slots(
                centre.name, today, today + timedelta(days=OPENING_DAYS)
            )
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the recycling centre: {err}") from err
        return RecyclingData(centre=centre, slots=slots)

    @callback
    def async_start_clock(self) -> None:
        """Update open/closed every minute, without querying the portal."""
        self.config_entry.async_on_unload(
            async_track_time_interval(
                self.hass,
                self._async_tick,
                timedelta(minutes=1),
            )
        )

    @callback
    def _async_tick(self, _now: datetime) -> None:
        self.async_update_listeners()


class AirQualityCoordinator(DataUpdateCoordinator[dict[date, AirForecast]]):
    """Fetch the air quality index of the commune, today and tomorrow."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
        address: Address,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} air quality",
            update_interval=AIR_INTERVAL,
        )
        self._client = client
        self._address = address

    async def _async_update_data(self) -> dict[date, AirForecast]:
        today = dt_util.now().date()
        try:
            forecasts = await self._client.async_air_quality(self._address.insee, today)
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the air quality: {err}") from err
        # date_modif has no time: the dataset metadata tells when it was
        # published, which shows late publications. Optional.
        try:
            published = await self._client.async_dataset_modified(DATASET_AIR_QUALITY)
        except DataAngersError:
            published = None
        if published is not None:
            published = dt_util.as_local(published)
            forecasts = [
                replace(f, updated=published)
                if f.updated is None or f.updated <= published.date()
                else f
                for f in forecasts
            ]
        return {f.day: f for f in forecasts if (f.day - today).days < AIR_DAYS}

    def forecast(self, offset: int) -> AirForecast | None:
        """The index of today (offset 0) or tomorrow (offset 1)."""
        day = dt_util.now().date() + timedelta(days=offset)
        return self.data.get(day)

    @callback
    def async_start_midnight_refresh(self) -> None:
        """Switch to the next day at midnight; tomorrow's index is known."""
        self.config_entry.async_on_unload(
            async_track_time_change(
                self.hass, self._async_tick, hour=0, minute=0, second=1
            )
        )

    @callback
    def _async_tick(self, _now: datetime) -> None:
        self.async_update_listeners()


@dataclass
class PollenData:
    """Species of the pollinarium sentinelle and when the data last changed."""

    species: list[PollenSpecies]
    updated: datetime | None

    @property
    def emitting(self) -> list[PollenSpecies]:
        """Species emitting pollen now."""
        return [s for s in self.species if s.emitting]

    def get(self, key: str) -> PollenSpecies | None:
        """A species by key."""
        return next((s for s in self.species if s.key == key), None)


class PollenCoordinator(DataUpdateCoordinator[PollenData]):
    """Fetch the state of the pollinarium sentinelle of Angers."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: DataAngersClient,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} pollen",
            update_interval=POLLEN_INTERVAL,
        )
        self._client = client

    async def _async_update_data(self) -> PollenData:
        try:
            species = await self._client.async_pollinarium()
            updated = await self._client.async_dataset_modified(DATASET_POLLINARIUM)
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the pollinarium: {err}") from err
        return PollenData(species=species, updated=updated)


class PollenIndexCoordinator(DataUpdateCoordinator[dict[date, PollenForecast]]):
    """Fetch the pollen index of the commune (Atmo Data), today and tomorrow."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: AtmoDataClient,
        address: Address,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} pollen index",
            update_interval=AIR_INTERVAL,
        )
        self._client = client
        self._address = address

    async def _async_update_data(self) -> dict[date, PollenForecast]:
        today = dt_util.now().date()
        try:
            forecasts = await self._client.async_pollen_index(
                self._address.insee, today
            )
        except AtmoDataAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the pollen index: {err}") from err
        # Today, tomorrow and the day after: at midnight, the new tomorrow is
        # already known.
        return {f.day: f for f in forecasts if 0 <= (f.day - today).days <= AIR_DAYS}

    def forecast(self, offset: int) -> PollenForecast | None:
        """The index of today (offset 0) or tomorrow (offset 1)."""
        day = dt_util.now().date() + timedelta(days=offset)
        return self.data.get(day)

    @callback
    def async_start_midnight_refresh(self) -> None:
        """Switch to the next day at midnight; tomorrow's index is known."""
        self.config_entry.async_on_unload(
            async_track_time_change(
                self.hass, self._async_tick, hour=0, minute=0, second=1
            )
        )

    @callback
    def _async_tick(self, _now: datetime) -> None:
        self.async_update_listeners()


@dataclass
class EpisodeDay:
    """Pollution episodes of one day in the department."""

    day: date
    episodes: list[PollutionEpisode]

    @property
    def level(self) -> str | None:
        """The worst procedure of the day, None if no state is known."""
        levels = [e.level for e in self.episodes if e.level is not None]
        return max(levels, key=EPISODE_RANK.__getitem__) if levels else None

    @property
    def active(self) -> list[PollutionEpisode]:
        """Episodes with a procedure (information or alert)."""
        return [e for e in self.episodes if e.level not in (None, "none")]


class EpisodeCoordinator(DataUpdateCoordinator[dict[date, EpisodeDay]]):
    """Fetch the pollution episodes of the department (Atmo Data)."""

    config_entry: DataAngersConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: DataAngersConfigEntry,
        client: AtmoDataClient,
        address: Address,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} pollution episodes",
            update_interval=AIR_INTERVAL,
        )
        self._client = client
        self._address = address

    @property
    def department(self) -> str:
        """Department of the address (episodes are decided by department)."""
        return self._address.insee[:2]

    async def _async_update_data(self) -> dict[date, EpisodeDay]:
        try:
            episodes = await self._client.async_episodes(self.department)
        except AtmoDataAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except DataAngersError as err:
            raise UpdateFailed(f"Error fetching the pollution episodes: {err}") from err
        days: dict[date, EpisodeDay] = {}
        for episode in episodes:
            days.setdefault(episode.day, EpisodeDay(episode.day, [])).episodes.append(
                episode
            )
        return days

    def day(self, offset: int) -> EpisodeDay | None:
        """Episodes of today (offset 0) or tomorrow (offset 1)."""
        return self.data.get(dt_util.now().date() + timedelta(days=offset))

    @callback
    def async_start_midnight_refresh(self) -> None:
        """Switch to the next day at midnight."""
        self.config_entry.async_on_unload(
            async_track_time_change(
                self.hass, self._async_tick, hour=0, minute=0, second=1
            )
        )

    @callback
    def _async_tick(self, _now: datetime) -> None:
        self.async_update_listeners()
