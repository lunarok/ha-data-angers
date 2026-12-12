"""Give back their default entity IDs to entities named by older versions.

Home Assistant builds an entity ID once, from the device name and the entity
name, and never changes it. The air and pollen devices and some entities were
renamed in 0.3.1 and 0.3.2 ("Air et pollens" -> "Qualité de l'air" and
"Pollen"), so the entities created before kept IDs such as
sensor.air_et_pollens_qualite_de_l_air. An entity is renamed only while its ID
is still the one Home Assistant generated from an older name: an ID chosen by
the user is never touched.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import slugify

from .const import DOMAIN, MODULE_AIR, MODULE_POLLEN

if TYPE_CHECKING:
    from . import DataAngersConfigEntry

_LOGGER = logging.getLogger(__name__)

LANGUAGES = ("fr", "en")
_TRANSLATIONS = Path(__file__).parent / "translations"

# Device names of earlier versions, by module and language.
OLD_DEVICE_NAMES: dict[str, dict[str, list[str]]] = {
    MODULE_AIR: {"fr": ["Air et pollens"], "en": ["Air and pollen"]},
    MODULE_POLLEN: {"fr": ["Pollens", "Air et pollens"], "en": ["Air and pollen"]},
}

# Entity names of 0.3.0 that changed since, by translation key and language.
OLD_ENTITY_NAMES: dict[str, dict[str, str]] = {
    "air_quality": {"fr": "Qualité de l'air", "en": "Air quality"},
    "air_quality_tomorrow": {
        "fr": "Qualité de l'air demain",
        "en": "Air quality tomorrow",
    },
    "pollen_emitting": {
        "fr": "Pollens en émission",
        "en": "Pollen species in emission",
    },
    "pollen_species": {"fr": "Pollen {species}", "en": "{species} pollen"},
}


def load_names() -> dict[str, dict[str, Any]]:
    """Device and entity names of this version, by language (blocking)."""
    names = {}
    for language in LANGUAGES:
        data = json.loads((_TRANSLATIONS / f"{language}.json").read_text("utf-8"))
        names[language] = {
            "device": {key: value["name"] for key, value in data["device"].items()},
            "entity": {
                key: value["name"]
                for platform in data["entity"].values()
                for key, value in platform.items()
                if "name" in value
            },
        }
    return names


def _module(device: dr.DeviceEntry | None, entry_id: str) -> str | None:
    if device is None:
        return None
    for domain, identifier in device.identifiers:
        if domain == DOMAIN and identifier.startswith(f"{entry_id}_"):
            return identifier.removeprefix(f"{entry_id}_")
    return None


def _object_id(device_name: str, entity_name: str, species: str | None) -> str:
    name = entity_name.replace("{species}", species or "")
    return slugify(f"{device_name} {name}")


async def async_rename_entities(
    hass: HomeAssistant,
    entry: DataAngersConfigEntry,
    species_names: dict[str, str],
) -> None:
    """Rename the air and pollen entities that kept an ID of an older version.

    species_names maps the key of a pollinarium species to its name, which is
    part of the name of its binary sensor.
    """
    names = await hass.async_add_executor_job(load_names)
    entities = er.async_get(hass)
    devices = dr.async_get(hass)
    species_prefix = f"{entry.unique_id}_pollen_"
    for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
        module = _module(
            devices.async_get(entity.device_id) if entity.device_id else None,
            entry.entry_id,
        )
        key = entity.translation_key
        if module not in OLD_DEVICE_NAMES or key is None:
            continue
        species = None
        if key == "pollen_species":
            species = species_names.get(entity.unique_id.removeprefix(species_prefix))
            if species is None:
                continue
        domain, object_id = entity.entity_id.split(".", 1)
        for language in LANGUAGES:
            current = names[language]
            new_id = _object_id(
                current["device"][module], current["entity"][key], species
            )
            old_ids = {
                _object_id(device, entity_name, species)
                for device in [
                    *OLD_DEVICE_NAMES[module][language],
                    current["device"][module],
                ]
                for entity_name in (
                    current["entity"][key],
                    OLD_ENTITY_NAMES.get(key, {}).get(language, current["entity"][key]),
                )
            } - {new_id}
            if object_id not in old_ids:
                continue
            new_entity_id = f"{domain}.{new_id}"
            if entities.async_get(new_entity_id):
                _LOGGER.warning(
                    "Not renaming %s: %s already exists",
                    entity.entity_id,
                    new_entity_id,
                )
                break
            _LOGGER.info("Renaming %s to %s", entity.entity_id, new_entity_id)
            entities.async_update_entity(entity.entity_id, new_entity_id=new_entity_id)
            break
