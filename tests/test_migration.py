"""Entity IDs left by older versions get the default ID of this version."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_POLLEN_SPECIES,
    DOMAIN,
)
from custom_components.data_angers.migration import (
    OLD_ENTITY_NAMES,
    load_names,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import RECORDED_ON, Portal, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
UID = CAMELIAS.unique_id

# (domain, key, device module, translation key) -> entity ID per old version.
# French system, as on an installation that followed 0.3.0 -> 0.3.1 -> 0.3.2.
FRENCH = [
    # Created by 0.3.0 under the "Air et pollens" device.
    (
        "sensor",
        "air_quality",
        "air",
        "air_quality",
        "air_et_pollens_qualite_de_l_air",
        "qualite_de_l_air_indice",
    ),
    (
        "sensor",
        "air_quality_o3",
        "air",
        "air_quality_o3",
        "air_et_pollens_indice_o3",
        "qualite_de_l_air_indice_o3",
    ),
    (
        "sensor",
        "pollen_emitting",
        "pollen",
        "pollen_emitting",
        "air_et_pollens_pollens_en_emission",
        "pollen_especes_en_emission",
    ),
    # Created by 0.3.1 under the "Pollens" device.
    (
        "sensor",
        "pollen_index",
        "pollen",
        "pollen_index",
        "pollens_indice",
        "pollen_indice",
    ),
    (
        "sensor",
        "pollen_index_grass",
        "pollen",
        "pollen_index_grass",
        "pollens_indice_graminees",
        "pollen_indice_graminees",
    ),
    (
        "binary_sensor",
        "pollen_betula_pendula",
        "pollen",
        "pollen_species",
        "pollens_bouleau_en_emission",
        "pollen_bouleau_en_emission",
    ),
]

ENGLISH = [
    (
        "sensor",
        "air_quality",
        "air",
        "air_quality",
        "air_and_pollen_air_quality",
        "air_quality_index",
    ),
    (
        "sensor",
        "pollen_emitting",
        "pollen",
        "pollen_emitting",
        "air_and_pollen_pollen_species_in_emission",
        "pollen_species_emitting",
    ),
    (
        "binary_sensor",
        "pollen_betula_pendula",
        "pollen",
        "pollen_species",
        "air_and_pollen_bouleau_pollen",
        "pollen_bouleau_emitting",
    ),
]


@pytest.fixture
async def paris(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Angers time, on the day the fixtures were recorded."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(f"{RECORDED_ON.isoformat()} 10:00:00+01:00")


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=UID,
        title=CAMELIAS.label,
        data={
            CONF_ADDRESS: CAMELIAS.as_dict(),
            CONF_LOCATION_SOURCE: "map",
            CONF_USERNAME: "test-user",
            CONF_PASSWORD: "test-password",
        },
        options={
            CONF_MODULES: ["air", "pollen"],
            CONF_POLLEN_SPECIES: ["betula_pendula"],
        },
    )
    entry.add_to_hass(hass)
    return entry


def _register(hass: HomeAssistant, entry: MockConfigEntry, rows, *, renamed=()):
    """Registry of an older version: old IDs, the devices of that time."""
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    for domain, key, module, translation_key, old_id, _new in rows:
        device = devices.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, f"{entry.entry_id}_{module}")},
        )
        entities.async_get_or_create(
            domain,
            DOMAIN,
            f"{UID}_{key}",
            config_entry=entry,
            device_id=device.id,
            translation_key=translation_key,
            suggested_object_id=f"mine_{key}" if key in renamed else old_id,
        )


@pytest.mark.usefixtures("paris")
@pytest.mark.parametrize(("language", "rows"), [("fr", FRENCH), ("en", ENGLISH)])
async def test_rename_old_ids(
    hass: HomeAssistant, portal: Portal, language: str, rows
) -> None:
    """IDs generated from older names become those of this version."""
    hass.config.language = language
    entry = _entry(hass)
    _register(hass, entry, rows)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entities = er.async_get(hass)
    for domain, key, _module, _tk, old_id, new_id in rows:
        assert entities.async_get_entity_id(domain, DOMAIN, f"{UID}_{key}") == (
            f"{domain}.{new_id}"
        ), old_id
        assert hass.states.get(f"{domain}.{new_id}") is not None


@pytest.mark.usefixtures("paris")
async def test_keep_ids_chosen_by_the_user(hass: HomeAssistant, portal: Portal) -> None:
    """An ID the user chose, or a current one, is left alone."""
    hass.config.language = "fr"
    entry = _entry(hass)
    _register(hass, entry, FRENCH, renamed={"air_quality", "pollen_index"})
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    entities = er.async_get(hass)
    assert entities.async_get_entity_id("sensor", DOMAIN, f"{UID}_air_quality") == (
        "sensor.mine_air_quality"
    )
    assert entities.async_get_entity_id("sensor", DOMAIN, f"{UID}_pollen_index") == (
        "sensor.mine_pollen_index"
    )
    # Renaming twice changes nothing.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entities.async_get_entity_id("sensor", DOMAIN, f"{UID}_pollen_emitting") == (
        "sensor.pollen_especes_en_emission"
    )


def test_old_names_are_translation_keys() -> None:
    """The names of older versions belong to entities that still exist."""
    names = load_names()
    for key, by_language in OLD_ENTITY_NAMES.items():
        for language, old in by_language.items():
            assert key in names[language]["entity"]
            assert old != names[language]["entity"][key]
