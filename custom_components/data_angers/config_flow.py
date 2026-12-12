"""Config flow for the Data Angers integration."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
)
from homeassistant.const import (
    ATTR_LATITUDE,
    ATTR_LONGITUDE,
    CONF_LOCATION,
    CONF_PASSWORD,
    CONF_USERNAME,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    LocationSelector,
    LocationSelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    Address,
    AtmoDataAuthError,
    AtmoDataClient,
    DataAngersClient,
    DataAngersError,
)
from .const import (
    ATMO_DATA_MODULES,
    AVAILABLE_MODULES,
    CONF_ADDRESS,
    CONF_CANDIDATE,
    CONF_COMMUNE,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_NUMBER,
    CONF_POLLEN_SPECIES,
    CONF_RECYCLING_CENTRE,
    CONF_STREET,
    CONF_ZONE,
    DOMAIN,
    NEAREST_CENTRE,
    SOURCE_ADDRESS,
    SOURCE_MAP,
    SOURCE_ZONE,
    SUBENTRY_STOP,
)
from .stop_flow import IrigoStopFlow

_LOGGER = logging.getLogger(__name__)

DEFAULT_ZONE = "zone.home"


def _modules_schema(default: list[str]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_MODULES, default=default): SelectSelector(
                SelectSelectorConfig(
                    options=AVAILABLE_MODULES,
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_MODULES,
                )
            )
        }
    )


# Where to request an Atmo Data account.
ATMO_DATA_SIGNUP = {"url": "https://admindata.atmo-france.org/inscription-api"}

ATMO_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): TextSelector(
            TextSelectorConfig(type=TextSelectorType.TEXT, autocomplete="username")
        ),
        vol.Required(CONF_PASSWORD): TextSelector(
            TextSelectorConfig(
                type=TextSelectorType.PASSWORD, autocomplete="current-password"
            )
        ),
    }
)


async def _async_check_atmo_data(hass: Any, user_input: dict[str, Any]) -> str | None:
    """Log in to Atmo Data; return an error key, or None if the account works."""
    client = AtmoDataClient(
        async_get_clientsession(hass),
        user_input[CONF_USERNAME].strip(),
        user_input[CONF_PASSWORD],
    )
    try:
        await client.async_login()
    except AtmoDataAuthError:
        return "invalid_auth"
    except DataAngersError:
        _LOGGER.exception("Error while logging in to Atmo Data")
        return "atmo_cannot_connect"
    return None


def _needs_atmo_data(modules: list[str]) -> bool:
    return any(module in ATMO_DATA_MODULES for module in modules)


class DataAngersConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Data Angers."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialise the flow."""
        self._address: Address | None = None
        self._source: str | None = None
        self._candidates: list[Address] = []
        self._modules: list[str] = []

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow (module selection)."""
        return DataAngersOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Irigo stops can always be added.

        Home Assistant reads this once per entry until it restarts, so it
        must not depend on the options.
        """
        return {SUBENTRY_STOP: IrigoStopFlow}

    @property
    def _client(self) -> DataAngersClient:
        return DataAngersClient(async_get_clientsession(self.hass))

    # Step 1: how to choose the location ------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask how the location should be chosen."""
        return self.async_show_menu(
            step_id="user", menu_options=[SOURCE_ZONE, SOURCE_ADDRESS, SOURCE_MAP]
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the location again (e.g. after moving)."""
        return self.async_show_menu(
            step_id="reconfigure",
            menu_options=[SOURCE_ZONE, SOURCE_ADDRESS, SOURCE_MAP],
        )

    # Step 2a: a Home Assistant zone ----------------------------------------

    async def async_step_zone(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Use the position of a zone."""
        errors: dict[str, str] = {}
        if user_input is not None:
            state = self.hass.states.get(user_input[CONF_ZONE])
            if (
                state is None
                or ATTR_LATITUDE not in state.attributes
                or ATTR_LONGITUDE not in state.attributes
            ):
                errors[CONF_ZONE] = "invalid_zone"
            else:
                return await self._async_resolve_point(
                    SOURCE_ZONE,
                    state.attributes[ATTR_LATITUDE],
                    state.attributes[ATTR_LONGITUDE],
                    errors,
                )
        return self.async_show_form(
            step_id="zone",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ZONE, default=DEFAULT_ZONE): EntitySelector(
                        EntitySelectorConfig(domain="zone")
                    )
                }
            ),
            errors=errors,
        )

    # Step 2b: a point on the map --------------------------------------------

    async def async_step_map(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Use a point picked on the map."""
        errors: dict[str, str] = {}
        if user_input is not None:
            location = user_input[CONF_LOCATION]
            return await self._async_resolve_point(
                SOURCE_MAP, location[ATTR_LATITUDE], location[ATTR_LONGITUDE], errors
            )
        return self.async_show_form(
            step_id="map",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_LOCATION,
                        default={
                            ATTR_LATITUDE: self.hass.config.latitude,
                            ATTR_LONGITUDE: self.hass.config.longitude,
                        },
                    ): LocationSelector(LocationSelectorConfig(radius=False))
                }
            ),
            errors=errors,
        )

    async def _async_resolve_point(
        self,
        source: str,
        latitude: float,
        longitude: float,
        errors: dict[str, str],
    ) -> ConfigFlowResult:
        """Find the closest address to a point, then ask for confirmation."""
        try:
            address = await self._client.async_nearest_address(latitude, longitude)
        except DataAngersError:
            _LOGGER.exception("Error while looking up the nearest address")
            errors["base"] = "cannot_connect"
        else:
            if address is not None:
                self._source = source
                self._address = address
                return await self.async_step_confirm()
            errors["base"] = "outside_area"
        step = getattr(self, f"async_step_{source}")
        # Show the same form again with the error.
        result: ConfigFlowResult = await step(None)
        result["errors"] = errors
        return result

    # Step 2c: a typed address -----------------------------------------------

    async def async_step_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search the address register."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                candidates = await self._client.async_search_addresses(
                    user_input[CONF_STREET].strip(),
                    (user_input.get(CONF_NUMBER) or "").strip() or None,
                    (user_input.get(CONF_COMMUNE) or "").strip() or None,
                )
            except DataAngersError:
                _LOGGER.exception("Error while searching addresses")
                errors["base"] = "cannot_connect"
            else:
                self._source = SOURCE_ADDRESS
                if len(candidates) == 1:
                    self._address = candidates[0]
                    return await self.async_step_confirm()
                if candidates:
                    self._candidates = candidates
                    return await self.async_step_pick()
                errors["base"] = "address_not_found"
        return self.async_show_form(
            step_id="address",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Optional(CONF_NUMBER): TextSelector(),
                        vol.Required(CONF_STREET): TextSelector(),
                        vol.Optional(CONF_COMMUNE): TextSelector(),
                    }
                ),
                user_input,
            ),
            errors=errors,
        )

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick one address among several matches."""
        if user_input is not None:
            self._address = self._candidates[int(user_input[CONF_CANDIDATE])]
            return await self.async_step_confirm()
        options = [
            SelectOptionDict(value=str(index), label=address.label)
            for index, address in enumerate(self._candidates)
        ]
        return self.async_show_form(
            step_id="pick",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_CANDIDATE): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
        )

    # Step 3: confirmation ----------------------------------------------------

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the address found and ask for confirmation."""
        assert self._address is not None
        if user_input is not None:
            if self.source == SOURCE_RECONFIGURE:
                entry = self._get_reconfigure_entry()
                new_id = self._address.unique_id
                if any(
                    other.unique_id == new_id and other.entry_id != entry.entry_id
                    for other in self._async_current_entries(include_ignore=False)
                ):
                    return self.async_abort(reason="already_configured")
                return self.async_update_reload_and_abort(
                    entry,
                    unique_id=new_id,
                    title=self._address.label,
                    data_updates=self._entry_data(),
                )
            await self.async_set_unique_id(self._address.unique_id)
            self._abort_if_unique_id_configured()
            return await self.async_step_modules()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={
                "address": self._address.label,
                "commune": self._address.commune,
            },
        )

    # Step 4: modules ---------------------------------------------------------

    async def async_step_modules(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the modules to enable."""
        assert self._address is not None
        if user_input is not None:
            self._modules = user_input[CONF_MODULES]
            if _needs_atmo_data(self._modules):
                return await self.async_step_atmo_data()
            return self._async_create()
        return self.async_show_form(
            step_id="modules", data_schema=_modules_schema(list(AVAILABLE_MODULES))
        )

    async def async_step_atmo_data(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the Atmo Data account (pollen module)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await _async_check_atmo_data(self.hass, user_input)
            if error is None:
                return self._async_create(
                    {
                        CONF_USERNAME: user_input[CONF_USERNAME].strip(),
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    }
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="atmo_data",
            data_schema=self.add_suggested_values_to_schema(
                ATMO_DATA_SCHEMA, {CONF_USERNAME: (user_input or {}).get(CONF_USERNAME)}
            ),
            errors=errors,
            description_placeholders=ATMO_DATA_SIGNUP,
        )

    def _async_create(self, account: dict[str, str] | None = None) -> ConfigFlowResult:
        assert self._address is not None
        return self.async_create_entry(
            title=self._address.label,
            data={**self._entry_data(), **(account or {})},
            options={CONF_MODULES: self._modules},
        )

    # Re-authentication (Atmo Data) -----------------------------------------

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Atmo Data refused the account, or none is stored."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the Atmo Data account again."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await _async_check_atmo_data(self.hass, user_input)
            if error is None:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_USERNAME: user_input[CONF_USERNAME].strip(),
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self.add_suggested_values_to_schema(
                ATMO_DATA_SCHEMA,
                {CONF_USERNAME: entry.data.get(CONF_USERNAME)},
            ),
            errors=errors,
            description_placeholders=ATMO_DATA_SIGNUP,
        )

    def _entry_data(self) -> dict[str, Any]:
        assert self._address is not None
        return {
            CONF_ADDRESS: self._address.as_dict(),
            CONF_LOCATION_SOURCE: self._source,
        }


class DataAngersOptionsFlow(OptionsFlow):
    """Change the enabled modules, the recycling centre and the pollen species."""

    def __init__(self) -> None:
        """Initialise the options flow."""
        self._options: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            self._options = user_input
            if _needs_atmo_data(user_input[CONF_MODULES]) and not (
                self.config_entry.data.get(CONF_USERNAME)
            ):
                return await self.async_step_atmo_data()
            return self.async_create_entry(data=user_input)
        options = self.config_entry.options
        current = [
            module
            for module in options.get(CONF_MODULES, AVAILABLE_MODULES)
            if module in AVAILABLE_MODULES
        ]
        centre = options.get(CONF_RECYCLING_CENTRE, NEAREST_CENTRE)
        centres = [SelectOptionDict(value=NEAREST_CENTRE, label=NEAREST_CENTRE)]
        client = DataAngersClient(async_get_clientsession(self.hass))
        try:
            found = await client.async_recycling_centres()
        except DataAngersError:
            _LOGGER.warning("Could not list the recycling centres")
            found = []
        centres.extend(
            SelectOptionDict(value=c.name, label=c.name)
            for c in sorted(found, key=lambda c: c.name)
        )
        if centre not in {option["value"] for option in centres}:
            centres.append(SelectOptionDict(value=centre, label=centre))
        chosen = list(options.get(CONF_POLLEN_SPECIES, []))
        try:
            species = await client.async_pollinarium()
        except DataAngersError:
            _LOGGER.warning("Could not list the pollen species")
            species = []
        pollen = [
            SelectOptionDict(value=s.key, label=f"{s.name} ({s.latin_name})")
            for s in sorted(species, key=lambda s: s.name)
        ]
        known = {option["value"] for option in pollen}
        pollen.extend(
            SelectOptionDict(value=key, label=key) for key in chosen if key not in known
        )
        schema = _modules_schema(current).extend(
            {
                vol.Required(CONF_RECYCLING_CENTRE, default=centre): SelectSelector(
                    SelectSelectorConfig(
                        options=centres,
                        mode=SelectSelectorMode.DROPDOWN,
                        translation_key=CONF_RECYCLING_CENTRE,
                    )
                ),
                vol.Optional(CONF_POLLEN_SPECIES, default=chosen): SelectSelector(
                    SelectSelectorConfig(
                        options=pollen,
                        multiple=True,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

    async def async_step_atmo_data(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the Atmo Data account when the pollen module is enabled."""
        errors: dict[str, str] = {}
        if user_input is not None:
            error = await _async_check_atmo_data(self.hass, user_input)
            if error is None:
                self.hass.config_entries.async_update_entry(
                    self.config_entry,
                    data={
                        **self.config_entry.data,
                        CONF_USERNAME: user_input[CONF_USERNAME].strip(),
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )
                return self.async_create_entry(data=self._options)
            errors["base"] = error
        return self.async_show_form(
            step_id="atmo_data",
            data_schema=self.add_suggested_values_to_schema(
                ATMO_DATA_SCHEMA, {CONF_USERNAME: (user_input or {}).get(CONF_USERNAME)}
            ),
            errors=errors,
            description_placeholders=ATMO_DATA_SIGNUP,
        )
