"""Places of 0.4.x (modules in the options, "stop" subentries) become devices."""

from __future__ import annotations

from datetime import UTC, datetime

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.data_angers.const import (
    CONF_ADDRESS,
    CONF_LINES,
    CONF_LOCATION_SOURCE,
    CONF_MODULES,
    CONF_POLLEN_SPECIES,
    CONF_RECYCLING_CENTRE,
    CONF_STOP_IDS,
    CONF_STOP_NAME,
    DOMAIN,
)
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import IRIGO_RECORDED_AT, IrigoFeeds, Portal, recorded_address

CAMELIAS = recorded_address("address_nearest_beaucouze")
UID = CAMELIAS.unique_id
ROUAIRIE = {
    CONF_STOP_NAME: "Rouairie",
    CONF_STOP_IDS: ["ROUAIR-E", "ROUAIRIE"],
    CONF_LINES: [],
}


async def test_migrate_place(
    hass: HomeAssistant,
    portal: Portal,
    irigo: IrigoFeeds,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Modules, settings and stops move to devices; entity IDs are kept."""
    await hass.config.async_set_time_zone("Europe/Paris")
    freezer.move_to(datetime.fromtimestamp(IRIGO_RECORDED_AT, UTC))
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        unique_id=UID,
        title=CAMELIAS.label,
        data={
            CONF_ADDRESS: CAMELIAS.as_dict(),
            CONF_LOCATION_SOURCE: "map",
            CONF_USERNAME: "test",
            CONF_PASSWORD: "test-password",
        },
        options={
            CONF_MODULES: ["waste", "air", "episodes", "pollen"],
            CONF_RECYCLING_CENTRE: "Brunelleries (Bouchemaine)",
            CONF_POLLEN_SPECIES: ["betula_pendula"],
        },
        subentries_data=[
            ConfigSubentryData(
                data=ROUAIRIE,
                subentry_type="stop",
                title="Rouairie",
                unique_id="Rouairie",
            )
        ],
    )
    entry.add_to_hass(hass)
    old_stop = next(iter(entry.subentries))
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    # What 0.4.x left in the registries, renamed by the user.
    waste = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{entry.entry_id}_waste")},
    )
    stop = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        config_subentry_id=old_stop,
        identifiers={(DOMAIN, f"{entry.entry_id}_irigo_{old_stop}")},
    )
    entities.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{UID}_next_collection_om",
        config_entry=entry,
        device_id=waste.id,
        suggested_object_id="ma_poubelle",
    )
    entities.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{UID}_irigo_{old_stop}_next_departure",
        config_entry=entry,
        config_subentry_id=old_stop,
        device_id=stop.id,
        suggested_object_id="mon_bus",
    )

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.options == {}
    by_kind = {s.data["kind"]: s for s in entry.subentries.values()}
    assert set(by_kind) == {"waste", "air", "pollen", "stop"}
    assert old_stop not in entry.subentries
    assert dict(by_kind["waste"].data) == {
        "kind": "waste",
        CONF_RECYCLING_CENTRE: "Brunelleries (Bouchemaine)",
    }
    assert dict(by_kind["air"].data) == {
        "kind": "air",
        "air_index": True,
        "episodes": True,
    }
    assert by_kind["pollen"].data[CONF_POLLEN_SPECIES] == ["betula_pendula"]
    assert dict(by_kind["stop"].data) == {"kind": "stop", "uid": old_stop, **ROUAIRIE}

    # Same entities, same devices, now under their device subentry.
    bin_ = entities.async_get("sensor.ma_poubelle")
    assert bin_ is not None
    assert bin_.config_subentry_id == by_kind["waste"].subentry_id
    assert hass.states.get("sensor.ma_poubelle") is not None
    moved = devices.async_get(waste.id)
    assert moved is not None
    assert moved.config_subentry_id == by_kind["waste"].subentry_id

    bus = entities.async_get("sensor.mon_bus")
    assert bus is not None
    assert bus.unique_id == f"{UID}_irigo_{old_stop}_next_departure"
    assert bus.config_subentry_id == by_kind["stop"].subentry_id
    assert hass.states.get("sensor.mon_bus") is not None
    moved = devices.async_get(stop.id)
    assert moved is not None
    assert moved.config_subentry_id == by_kind["stop"].subentry_id


async def test_migrate_empty_place(hass: HomeAssistant, portal: Portal) -> None:
    """A place with no module and no stop keeps no device."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=UID,
        title=CAMELIAS.label,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
        options={CONF_MODULES: []},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.subentries == {}


async def test_newer_version(hass: HomeAssistant) -> None:
    """A place saved by a newer version is not loaded."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=3,
        unique_id=UID,
        data={CONF_ADDRESS: CAMELIAS.as_dict(), CONF_LOCATION_SOURCE: "map"},
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
