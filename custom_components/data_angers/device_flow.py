"""Add a device to a place: one button, then the kind of device.

Waste, air quality and pollen exist once per place; Irigo stops as many times
as wanted. The settings of a device (recycling centre, pollen species, lines
of a stop…) are changed with its Reconfigure button.
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.helpers.update_coordinator import UpdateFailed

from .api import Address, DataAngersClient, DataAngersError
from .const import (
    CONF_ADDRESS,
    CONF_AIR_INDEX,
    CONF_CENTRE,
    CONF_EPISODES,
    CONF_KIND,
    CONF_LINES,
    CONF_PARKING,
    CONF_POLLEN_SPECIES,
    CONF_RADIUS,
    CONF_RECYCLING_CENTRE,
    CONF_SEARCH,
    CONF_STOP,
    CONF_STOP_IDS,
    CONF_STOP_NAME,
    DEFAULT_WORKS_RADIUS,
    KIND_AIR,
    KIND_DROPOFF,
    KIND_PARKING,
    KIND_POLLEN,
    KIND_STOP,
    KIND_WASTE,
    KIND_WORKS,
    NEAREST_CENTRE,
    NEAREST_STOPS,
    SINGLE_KINDS,
)
from .devices import (
    device_subentry,
    kind_of,
    parking_subentry_data,
    stop_subentry_data,
    works_subentry_data,
)
from .flow_common import ATMO_DATA_SCHEMA, ATMO_DATA_SIGNUP, async_check_atmo_data
from .irigo import Line, StopArea, Timetable
from .parking import CarPark, async_car_parks, distance_m
from .transport import gtfs_store

_LOGGER = logging.getLogger(__name__)


def _line_label(timetable: Timetable, line: Line) -> str:
    route = timetable.routes.get(line.route_id)
    name = route.short_name if route else line.route_id
    destinations = " / ".join(line.headsigns[:2])
    return f"{name} → {destinations}"


def _lines_summary(timetable: Timetable, area: StopArea) -> str:
    names: list[str] = []
    for line in timetable.lines(area.stop_ids):
        route = timetable.routes.get(line.route_id)
        name = route.short_name if route else line.route_id
        if name not in names:
            names.append(name)
    return ", ".join(names)


class DeviceFlow(ConfigSubentryFlow):
    """Add or change a device of a place."""

    def __init__(self) -> None:
        """Initialise the flow."""
        self._timetable: Timetable | None = None
        self._areas: list[StopArea] = []
        self._area: StopArea | None = None
        # A waste, air or pollen device waiting for the Atmo Data account.
        self._pending: tuple[str, dict[str, Any]] | None = None
        self._parks: list[CarPark] = []

    @property
    def _client(self) -> DataAngersClient:
        return DataAngersClient(async_get_clientsession(self.hass))

    def _existing_kinds(self) -> set[str]:
        return {
            kind
            for subentry in self._get_entry().subentries.values()
            if (kind := kind_of(subentry)) in SINGLE_KINDS
        }

    # Choice of the kind ------------------------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Which kind of device: the ones of the place not added yet, a stop."""
        existing = self._existing_kinds()
        options = [kind for kind in SINGLE_KINDS if kind not in existing]
        address = Address.from_dict(self._get_entry().data[CONF_ADDRESS])
        return self.async_show_menu(
            step_id="user",
            menu_options=[*options, KIND_STOP, KIND_PARKING, KIND_WORKS],
            description_placeholders={"address": address.label},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change the settings of a device."""
        kind = kind_of(self._get_reconfigure_subentry())
        if kind == KIND_WASTE:
            return await self.async_step_waste()
        if kind == KIND_AIR:
            return await self.async_step_air()
        if kind == KIND_POLLEN:
            return await self.async_step_pollen()
        if kind in (KIND_PARKING, KIND_DROPOFF):
            return self.async_abort(reason="no_settings")
        if kind == KIND_WORKS:
            return await self.async_step_works()
        return await self.async_step_stop_lines()

    def _current(self) -> dict[str, Any]:
        if self.source == SOURCE_RECONFIGURE:
            return dict(self._get_reconfigure_subentry().data)
        return {}

    def _finish(self, kind: str, data: dict[str, Any]) -> SubentryFlowResult:
        """Create the device, or save its new settings."""
        if self.source == SOURCE_RECONFIGURE:
            subentry = self._get_reconfigure_subentry()
            return self.async_update_and_abort(
                self._get_entry(), subentry, data={**subentry.data, **data}
            )
        if kind in (KIND_AIR, KIND_POLLEN) and self._needs_account(kind, data):
            self._pending = (kind, data)
            return self.async_show_form(
                step_id="atmo_data",
                data_schema=ATMO_DATA_SCHEMA,
                description_placeholders=ATMO_DATA_SIGNUP,
            )
        created = device_subentry(self.hass, kind, data)
        return self.async_create_entry(
            title=created["title"],
            data=created["data"],
            unique_id=created["unique_id"],
        )

    def _needs_account(self, kind: str, data: dict[str, Any]) -> bool:
        entry = self._get_entry()
        if entry.data.get(CONF_USERNAME) and entry.data.get(CONF_PASSWORD):
            return False
        return kind == KIND_POLLEN or bool(data.get(CONF_EPISODES))

    async def async_step_atmo_data(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The Atmo Data account, shared by Pollen and pollution episodes."""
        assert self._pending is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await async_check_atmo_data(self.hass, user_input)
            if error is None:
                entry = self._get_entry()
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={
                        **entry.data,
                        CONF_USERNAME: user_input[CONF_USERNAME].strip(),
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )
                kind, data = self._pending
                return self._finish(kind, data)
            errors["base"] = error
        return self.async_show_form(
            step_id="atmo_data",
            data_schema=self.add_suggested_values_to_schema(
                ATMO_DATA_SCHEMA, {CONF_USERNAME: (user_input or {}).get(CONF_USERNAME)}
            ),
            errors=errors,
            description_placeholders=ATMO_DATA_SIGNUP,
        )

    # Waste -------------------------------------------------------------------

    async def async_step_waste(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Collections of the address, and a recycling centre."""
        if user_input is not None:
            return self._finish(KIND_WASTE, user_input)
        centre = self._current().get(CONF_RECYCLING_CENTRE, NEAREST_CENTRE)
        centres = [SelectOptionDict(value=NEAREST_CENTRE, label=NEAREST_CENTRE)]
        try:
            found = await self._client.async_recycling_centres()
        except DataAngersError:
            _LOGGER.warning("Could not list the recycling centres")
            found = []
        centres.extend(
            SelectOptionDict(value=c.name, label=c.name)
            for c in sorted(found, key=lambda c: c.name)
        )
        if centre not in {option["value"] for option in centres}:
            centres.append(SelectOptionDict(value=centre, label=centre))
        return self.async_show_form(
            step_id="waste",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_RECYCLING_CENTRE, default=centre): SelectSelector(
                        SelectSelectorConfig(
                            options=centres,
                            mode=SelectSelectorMode.DROPDOWN,
                            translation_key=CONF_RECYCLING_CENTRE,
                        )
                    )
                }
            ),
        )

    # Air quality -------------------------------------------------------------

    async def async_step_dropoff(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Drop-off points near the address: nothing to set."""
        if user_input is not None:
            return self._finish(KIND_DROPOFF, {})
        address = Address.from_dict(self._get_entry().data[CONF_ADDRESS])
        return self.async_show_form(
            step_id="dropoff",
            data_schema=vol.Schema({}),
            description_placeholders={"address": address.label},
        )

    async def async_step_air(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The index of the commune, and the pollution episodes."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_AIR_INDEX] or user_input[CONF_EPISODES]:
                return self._finish(KIND_AIR, user_input)
            errors["base"] = "nothing_selected"
        current = self._current()
        return self.async_show_form(
            step_id="air",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_AIR_INDEX, default=current.get(CONF_AIR_INDEX, True)
                    ): BooleanSelector(),
                    vol.Required(
                        CONF_EPISODES, default=current.get(CONF_EPISODES, False)
                    ): BooleanSelector(),
                }
            ),
            errors=errors,
        )

    # Pollen ------------------------------------------------------------------

    async def async_step_pollen(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Pollen index, and the pollinarium species to follow one by one."""
        if user_input is not None:
            return self._finish(
                KIND_POLLEN,
                {CONF_POLLEN_SPECIES: list(user_input.get(CONF_POLLEN_SPECIES, []))},
            )
        chosen = list(self._current().get(CONF_POLLEN_SPECIES, []))
        try:
            species = await self._client.async_pollinarium()
        except DataAngersError:
            _LOGGER.warning("Could not list the pollen species")
            species = []
        options = [
            SelectOptionDict(value=s.key, label=f"{s.name} ({s.latin_name})")
            for s in sorted(species, key=lambda s: s.name)
        ]
        known = {option["value"] for option in options}
        options.extend(
            SelectOptionDict(value=key, label=key) for key in chosen if key not in known
        )
        return self.async_show_form(
            step_id="pollen",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_POLLEN_SPECIES, default=chosen): SelectSelector(
                        SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )

    # Irigo stop --------------------------------------------------------------

    async def _async_timetable(self) -> Timetable:
        if self._timetable is None:
            self._timetable = await gtfs_store(self.hass, self._client).async_timetable(
                set()
            )
        return self._timetable

    async def async_step_stop(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Search a stop by name, or list the ones close to the location."""
        errors: dict[str, str] = {}
        try:
            timetable = await self._async_timetable()
        except UpdateFailed:
            _LOGGER.exception("Error while loading the Irigo timetable")
            return self.async_abort(reason="cannot_connect")
        entry = self._get_entry()
        address = Address.from_dict(entry.data[CONF_ADDRESS])
        if user_input is not None:
            text = (user_input.get(CONF_SEARCH) or "").strip()
            followed = {
                s.data.get(CONF_STOP_NAME)
                for s in entry.subentries.values()
                if kind_of(s) == KIND_STOP
            }
            if text:
                found = [(a, None) for a in timetable.search(text)]
            else:
                found = list(
                    timetable.nearest(
                        address.latitude, address.longitude, NEAREST_STOPS
                    )
                )
            found = [(a, d) for a, d in found if a.name not in followed]
            if found:
                self._areas = [a for a, _ in found]
                return self.async_show_form(
                    step_id="stop_pick",
                    data_schema=vol.Schema(
                        {
                            vol.Required(CONF_STOP): SelectSelector(
                                SelectSelectorConfig(
                                    options=[
                                        SelectOptionDict(
                                            value=str(index),
                                            label=(
                                                f"{area.name} · "
                                                f"{_lines_summary(timetable, area)}"
                                                + (
                                                    f" · {round(distance)} m"
                                                    if distance is not None
                                                    else ""
                                                )
                                            ),
                                        )
                                        for index, (area, distance) in enumerate(found)
                                    ],
                                    mode=SelectSelectorMode.LIST,
                                )
                            )
                        }
                    ),
                )
            errors["base"] = "stop_not_found"
        return self.async_show_form(
            step_id="stop",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Optional(CONF_SEARCH): TextSelector()}), user_input
            ),
            errors=errors,
            description_placeholders={"address": address.label},
        )

    async def async_step_stop_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """A stop was picked in the list."""
        if user_input is None:
            return await self.async_step_stop()
        self._area = self._areas[int(user_input[CONF_STOP])]
        return await self.async_step_stop_lines()

    async def async_step_stop_lines(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Choose the lines and directions to follow."""
        try:
            timetable = await self._async_timetable()
        except UpdateFailed:
            _LOGGER.exception("Error while loading the Irigo timetable")
            return self.async_abort(reason="cannot_connect")
        if self._area is None:
            # Reconfigure: the stop of the subentry, found by name.
            name = self._current().get(CONF_STOP_NAME, "")
            self._area = timetable.stop_area(name)
            if self._area is None:
                return self.async_abort(reason="stop_gone")
        lines = timetable.lines(self._area.stop_ids)
        keys = [line.key for line in lines]
        errors: dict[str, str] = {}
        if user_input is not None:
            chosen = [key for key in keys if key in user_input[CONF_LINES]]
            if chosen:
                data = {
                    CONF_STOP_NAME: self._area.name,
                    CONF_STOP_IDS: list(self._area.stop_ids),
                    # All the lines: an empty list, so new lines are followed too.
                    CONF_LINES: [] if len(chosen) == len(keys) else chosen,
                }
                if self.source == SOURCE_RECONFIGURE:
                    return self._finish(KIND_STOP, data)
                created = stop_subentry_data(self._area.name, data)
                return self.async_create_entry(
                    title=created["title"],
                    data=created["data"],
                    unique_id=created["unique_id"],
                )
            errors["base"] = "no_line"
        current = self._current().get(CONF_LINES) or keys
        return self.async_show_form(
            step_id="stop_lines",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_LINES, default=[k for k in keys if k in current]
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(
                                    value=line.key, label=_line_label(timetable, line)
                                )
                                for line in lines
                            ],
                            multiple=True,
                            mode=SelectSelectorMode.LIST,
                        )
                    )
                }
            ),
            errors=errors,
            description_placeholders={"stop": self._area.name},
        )

    # Car park ----------------------------------------------------------------

    async def async_step_parking(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Choose a car park, the closest to the place first."""
        entry = self._get_entry()
        if user_input is not None:
            park = next(
                (p for p in self._parks if p.name == user_input[CONF_PARKING]), None
            )
            if park is not None:
                created = parking_subentry_data(park.name, park.title)
                return self.async_create_entry(
                    title=created["title"],
                    data=created["data"],
                    unique_id=created["unique_id"],
                )
        try:
            parks = await async_car_parks(self._client)
        except DataAngersError:
            _LOGGER.exception("Error while listing the car parks")
            return self.async_abort(reason="parking_cannot_connect")
        followed = {
            s.data.get(CONF_PARKING)
            for s in entry.subentries.values()
            if kind_of(s) == KIND_PARKING
        }
        address = Address.from_dict(entry.data[CONF_ADDRESS])

        def distance(park: CarPark) -> float | None:
            info = park.info
            if info is None or info.latitude is None or info.longitude is None:
                return None
            return distance_m(
                address.latitude, address.longitude, info.latitude, info.longitude
            )

        found = [(p, distance(p)) for p in parks if p.name not in followed]
        if not found:
            return self.async_abort(reason="no_parking")
        found.sort(key=lambda pd: (pd[1] is None, pd[1] or 0, pd[0].title))
        self._parks = [p for p, _ in found]
        french = self.hass.config.language.startswith("fr")
        options = []
        for park, metres in found:
            parts = [park.title]
            if park.info and park.info.capacity:
                parts.append(f"{park.info.capacity} {'places' if french else 'spaces'}")
            if metres is not None and metres >= 1000:
                km = f"{metres / 1000:.1f}"
                parts.append(f"{km.replace('.', ',') if french else km} km")
            elif metres is not None:
                parts.append(f"{round(metres)} m")
            options.append(SelectOptionDict(value=park.name, label=" · ".join(parts)))
        return self.async_show_form(
            step_id="parking",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PARKING): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            description_placeholders={"address": address.label},
        )

    # Works -------------------------------------------------------------------

    async def async_step_works(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Works within a radius of the place, or of a zone."""
        errors: dict[str, str] = {}
        current = self._current()
        if user_input is not None:
            zone = user_input.get(CONF_CENTRE) or None
            state = self.hass.states.get(zone) if zone else None
            if zone and (state is None or "latitude" not in state.attributes):
                errors[CONF_CENTRE] = "invalid_zone"
            else:
                name = state.name if state else None
                created = works_subentry_data(
                    self.hass, zone, name, int(user_input[CONF_RADIUS])
                )
                editing = (
                    self._get_reconfigure_subentry().subentry_id
                    if self.source == SOURCE_RECONFIGURE
                    else None
                )
                followed = {
                    s.data.get(CONF_CENTRE)
                    for s in self._get_entry().subentries.values()
                    if s.data.get(CONF_KIND) == KIND_WORKS and s.subentry_id != editing
                }
                if zone in followed:
                    errors[CONF_CENTRE] = "works_already_followed"
                elif editing:
                    return self.async_update_and_abort(
                        self._get_entry(),
                        self._get_reconfigure_subentry(),
                        unique_id=created["unique_id"],
                        title=created["title"],
                        data=created["data"],
                    )
                else:
                    return self.async_create_entry(
                        title=created["title"],
                        data=created["data"],
                        unique_id=created["unique_id"],
                    )
        address = Address.from_dict(self._get_entry().data[CONF_ADDRESS])
        suggested = {
            CONF_CENTRE: current.get(CONF_CENTRE),
            CONF_RADIUS: current.get(CONF_RADIUS, DEFAULT_WORKS_RADIUS),
            **(user_input or {}),
        }
        return self.async_show_form(
            step_id="works",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Optional(CONF_CENTRE): EntitySelector(
                            EntitySelectorConfig(domain="zone")
                        ),
                        vol.Required(CONF_RADIUS): NumberSelector(
                            NumberSelectorConfig(
                                min=100,
                                max=10000,
                                step=100,
                                unit_of_measurement="m",
                                mode=NumberSelectorMode.BOX,
                            )
                        ),
                    }
                ),
                suggested,
            ),
            errors=errors,
            description_placeholders={"address": address.label},
        )
