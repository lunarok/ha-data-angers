"""Subentry flow of the Irigo module: follow a stop and some of its lines."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from homeassistant.helpers.update_coordinator import UpdateFailed

from .api import Address, DataAngersClient
from .const import (
    CONF_ADDRESS,
    CONF_LINES,
    CONF_SEARCH,
    CONF_STOP,
    CONF_STOP_IDS,
    CONF_STOP_NAME,
    NEAREST_STOPS,
    SUBENTRY_STOP,
)
from .irigo import Line, StopArea, Timetable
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


class IrigoStopFlow(ConfigSubentryFlow):
    """Follow an Irigo stop: choose it, then its lines and directions."""

    def __init__(self) -> None:
        """Initialise the flow."""
        self._timetable: Timetable | None = None
        self._areas: list[StopArea] = []
        self._area: StopArea | None = None

    async def _async_timetable(self) -> Timetable:
        if self._timetable is None:
            client = DataAngersClient(async_get_clientsession(self.hass))
            self._timetable = await gtfs_store(self.hass, client).async_timetable(set())
        return self._timetable

    async def async_step_user(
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
                s.unique_id
                for s in entry.subentries.values()
                if s.subentry_type == SUBENTRY_STOP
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
                    step_id="stop",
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
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Optional(CONF_SEARCH): TextSelector()}), user_input
            ),
            errors=errors,
            description_placeholders={"address": address.label},
        )

    async def async_step_stop(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """A stop was picked in the list."""
        if user_input is None:
            return await self.async_step_user()
        self._area = self._areas[int(user_input[CONF_STOP])]
        return await self.async_step_lines()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change the lines followed at a stop."""
        try:
            timetable = await self._async_timetable()
        except UpdateFailed:
            _LOGGER.exception("Error while loading the Irigo timetable")
            return self.async_abort(reason="cannot_connect")
        subentry = self._get_reconfigure_subentry()
        self._area = timetable.stop_area(subentry.data[CONF_STOP_NAME])
        if self._area is None:
            return self.async_abort(reason="stop_gone")
        return await self.async_step_lines()

    async def async_step_lines(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Choose the lines and directions to follow."""
        assert self._area is not None
        timetable = await self._async_timetable()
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
                    return self.async_update_and_abort(
                        self._get_entry(), self._get_reconfigure_subentry(), data=data
                    )
                return self.async_create_entry(
                    title=self._area.name, data=data, unique_id=self._area.name
                )
            errors["base"] = "no_line"
        if self.source == SOURCE_RECONFIGURE:
            current = self._get_reconfigure_subentry().data.get(CONF_LINES) or keys
        else:
            current = keys
        return self.async_show_form(
            step_id="lines",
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
