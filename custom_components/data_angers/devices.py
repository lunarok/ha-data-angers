"""Devices of a place, as config subentries, and the migration from modules.

Up to 0.4.x the modules of a place were ticked in its options and the Irigo
stops were subentries of type "stop". Since 0.5.0 every device is a subentry
of type "device", whose kind is chosen when adding it: one button for all.
"""

from __future__ import annotations

import inspect
import logging
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigSubentry, ConfigSubentryData
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import (
    CONF_AIR_INDEX,
    CONF_CENTRE,
    CONF_EPISODES,
    CONF_KIND,
    CONF_MODULES,
    CONF_PARKING,
    CONF_POLLEN_SPECIES,
    CONF_RADIUS,
    CONF_RECYCLING_CENTRE,
    CONF_STOP_NAME,
    CONF_UID,
    DOMAIN,
    KIND_AIR,
    KIND_DROPOFF,
    KIND_PARKING,
    KIND_POLLEN,
    KIND_STOP,
    KIND_TITLES,
    KIND_WASTE,
    KIND_WORKS,
    MODULE_AIR,
    MODULE_DROPOFF,
    MODULE_EPISODES,
    MODULE_PARKING,
    MODULE_POLLEN,
    MODULE_TRANSPORT,
    MODULE_WASTE,
    MODULE_WORKS,
    NEAREST_CENTRE,
    SUBENTRY_DEVICE,
    SUBENTRY_STOP,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

# Recent Home Assistant versions give a device a single config entry and
# subentry, moved with new_config_subentry_id; 2026.3 adds then removes.
_SINGLE_SUBENTRY = (
    "new_config_subentry_id"
    in inspect.signature(dr.DeviceRegistry.async_update_device).parameters
)

# Device identifier suffix ({entry_id}_{module}) -> kind of its subentry.
_DEVICE_KINDS = {
    MODULE_WASTE: KIND_WASTE,
    MODULE_AIR: KIND_AIR,
    MODULE_POLLEN: KIND_POLLEN,
}


def kind_title(hass: HomeAssistant, kind: str) -> str:
    """Title of a waste, air quality or pollen subentry."""
    language = "fr" if hass.config.language.startswith("fr") else "en"
    return KIND_TITLES[language][kind]


def kind_of(subentry: ConfigSubentry) -> str | None:
    """Kind of a device subentry (None for another type)."""
    if subentry.subentry_type == SUBENTRY_DEVICE:
        return subentry.data.get(CONF_KIND)
    return None


def device_subentry(
    hass: HomeAssistant, kind: str, data: dict[str, Any] | None = None
) -> ConfigSubentryData:
    """A waste, air quality or pollen subentry, ready to be added."""
    return ConfigSubentryData(
        data={CONF_KIND: kind, **(data or {})},
        subentry_type=SUBENTRY_DEVICE,
        title=kind_title(hass, kind),
        unique_id=kind,
    )


def stop_subentry_data(
    name: str, data: dict[str, Any], uid: str | None = None
) -> ConfigSubentryData:
    """An Irigo stop subentry, ready to be added."""
    payload = {CONF_KIND: KIND_STOP, **data}
    if uid:
        payload[CONF_UID] = uid
    return ConfigSubentryData(
        data=payload,
        subentry_type=SUBENTRY_DEVICE,
        title=name,
        unique_id=f"{KIND_STOP}_{name}",
    )


def subentries_from_modules(
    hass: HomeAssistant, modules: list[str], options: dict[str, Any]
) -> list[ConfigSubentryData]:
    """Device subentries for modules ticked in the first step or in 0.4.x."""
    subentries = []
    if MODULE_WASTE in modules:
        subentries.append(
            device_subentry(
                hass,
                KIND_WASTE,
                {
                    CONF_RECYCLING_CENTRE: options.get(
                        CONF_RECYCLING_CENTRE, NEAREST_CENTRE
                    )
                },
            )
        )
    if MODULE_DROPOFF in modules:
        subentries.append(device_subentry(hass, KIND_DROPOFF))
    if MODULE_AIR in modules or MODULE_EPISODES in modules:
        subentries.append(
            device_subentry(
                hass,
                KIND_AIR,
                {
                    CONF_AIR_INDEX: MODULE_AIR in modules,
                    CONF_EPISODES: MODULE_EPISODES in modules,
                },
            )
        )
    if MODULE_POLLEN in modules:
        subentries.append(
            device_subentry(
                hass,
                KIND_POLLEN,
                {CONF_POLLEN_SPECIES: list(options.get(CONF_POLLEN_SPECIES, []))},
            )
        )
    return subentries


def entry_modules(entry: ConfigEntry) -> tuple[list[str], dict[str, str]]:
    """Modules of a place and the subentry of each, from its devices."""
    modules: list[str] = []
    subentry_of: dict[str, str] = {}
    for subentry_id, subentry in entry.subentries.items():
        kind = kind_of(subentry)
        if kind == KIND_WASTE:
            found = [MODULE_WASTE]
        elif kind == KIND_AIR:
            found = [MODULE_AIR] if subentry.data.get(CONF_AIR_INDEX, True) else []
            if subentry.data.get(CONF_EPISODES):
                found.append(MODULE_EPISODES)
            # The air device holds the episode sensors too.
            subentry_of[MODULE_AIR] = subentry_id
        elif kind == KIND_POLLEN:
            found = [MODULE_POLLEN]
        elif kind == KIND_STOP:
            found = [MODULE_TRANSPORT]
        elif kind == KIND_PARKING:
            found = [MODULE_PARKING]
        elif kind == KIND_WORKS:
            found = [MODULE_WORKS]
        elif kind == KIND_DROPOFF:
            found = [MODULE_DROPOFF]
        else:
            continue
        for module in found:
            if module not in modules:
                modules.append(module)
            subentry_of.setdefault(module, subentry_id)
    return modules, subentry_of


def subentry_settings(entry: ConfigEntry, kind: str) -> dict[str, Any]:
    """Data of the waste, air quality or pollen subentry ({} if none)."""
    for subentry in entry.subentries.values():
        if kind_of(subentry) == kind:
            return dict(subentry.data)
    return {}


@callback
def async_migrate_to_devices(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Turn the modules and stops of 0.4.x into device subentries.

    Entities keep their unique ids and entity ids: they and their devices are
    only moved to the new subentries.
    """
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    modules = list(entry.options.get(CONF_MODULES, []))
    created: dict[str, str] = {}
    for data in subentries_from_modules(hass, modules, dict(entry.options)):
        subentry = _subentry(data)
        hass.config_entries.async_add_subentry(entry, subentry)
        created[data["data"][CONF_KIND]] = subentry.subentry_id
    # Devices of the place: {entry_id}_{module}.
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        suffix = next(
            (
                identifier.removeprefix(f"{entry.entry_id}_")
                for domain, identifier in device.identifiers
                if domain == DOMAIN and identifier.startswith(f"{entry.entry_id}_")
            ),
            None,
        )
        kind = _DEVICE_KINDS.get(suffix or "")
        subentry_id = created.get(kind or "")
        if subentry_id is None:
            continue
        _move_device(devices, entities, entry, device, None, subentry_id)
    # Irigo stops of 0.4.x: same data, the old id kept for the unique ids.
    for old_id, old in list(entry.subentries.items()):
        if old.subentry_type != SUBENTRY_STOP:
            continue
        name = old.data[CONF_STOP_NAME]
        subentry = _subentry(stop_subentry_data(name, dict(old.data), old_id))
        hass.config_entries.async_add_subentry(entry, subentry)
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
            if _device_subentry(device, entry.entry_id) == old_id:
                _move_device(
                    devices, entities, entry, device, old_id, subentry.subentry_id
                )
        for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
            if entity.config_subentry_id == old_id:
                entities.async_update_entity(
                    entity.entity_id, config_subentry_id=subentry.subentry_id
                )
        hass.config_entries.async_remove_subentry(entry, old_id)
    _LOGGER.info(
        "Data Angers %s: modules %s moved to devices", entry.title, modules or "none"
    )


def _subentry(data: ConfigSubentryData) -> ConfigSubentry:
    return ConfigSubentry(
        data=MappingProxyType(dict(data["data"])),
        subentry_type=data["subentry_type"],
        title=data["title"],
        unique_id=data["unique_id"],
    )


def _move_device(
    devices: dr.DeviceRegistry,
    entities: er.EntityRegistry,
    entry: ConfigEntry,
    device: dr.DeviceEntry,
    old: str | None,
    new: str,
) -> None:
    if _SINGLE_SUBENTRY:
        devices.async_update_device(device.id, new_config_subentry_id=new)
    else:
        devices.async_update_device(
            device.id, add_config_entry_id=entry.entry_id, add_config_subentry_id=new
        )
        devices.async_update_device(
            device.id,
            remove_config_entry_id=entry.entry_id,
            remove_config_subentry_id=old,
        )
    for entity in er.async_entries_for_device(
        entities, device.id, include_disabled_entities=True
    ):
        if entity.config_entry_id == entry.entry_id:
            entities.async_update_entity(entity.entity_id, config_subentry_id=new)


def _device_subentry(device: dr.DeviceEntry, entry_id: str) -> str | None:
    """The subentry of a device in an entry (None: the entry itself)."""
    if _SINGLE_SUBENTRY:
        return device.config_subentry_id
    subentries = device.config_entries_subentries.get(entry_id, {None})
    return next(iter(subentries))


def parking_subentry_data(name: str, title: str) -> ConfigSubentryData:
    """A car park subentry, ready to be added (name: the live one)."""
    return ConfigSubentryData(
        data={CONF_KIND: KIND_PARKING, CONF_PARKING: name},
        subentry_type=SUBENTRY_DEVICE,
        title=title,
        unique_id=f"{KIND_PARKING}_{name}",
    )


def works_subentry_data(
    hass: HomeAssistant, zone: str | None, zone_name: str | None, radius: int
) -> ConfigSubentryData:
    """A Works subentry: around the place, or around a zone."""
    title = kind_title(hass, KIND_WORKS)
    if zone:
        title = f"{title} ({zone_name or zone})"
    data: dict[str, Any] = {CONF_KIND: KIND_WORKS, CONF_RADIUS: radius}
    if zone:
        data[CONF_CENTRE] = zone
    return ConfigSubentryData(
        data=data,
        subentry_type=SUBENTRY_DEVICE,
        title=title,
        unique_id=f"{KIND_WORKS}_{zone or 'place'}",
    )
