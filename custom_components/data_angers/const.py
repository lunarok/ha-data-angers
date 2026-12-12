"""Constants for the Data Angers integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "data_angers"

API_BASE_URL: Final = "https://data.angers.fr/api/explore/v2.1/catalog/datasets"
USER_AGENT: Final = (
    "HomeAssistant-DataAngers (+https://github.com/lunarok/ha-data-angers)"
)
REQUEST_TIMEOUT: Final = 20

# Datasets
DATASET_ADDRESSES: Final = "ref_loc_adresse"
DATASET_SECTORS: Final = "secteurs-de-collecte-tri-et-plus"
DATASET_CALENDAR: Final = "calendrier-tri-et-plus"
DATASET_RECYCLING_CENTRES: Final = "decheterie-angers-loire-metropole"
DATASET_RECYCLING_HOURS: Final = "decheterie_horaires"

# Distance (in metres) used to find the address closest to a point.
NEAREST_ADDRESS_RADIUS: Final = 100
# Maximum number of candidates shown when searching for an address.
MAX_ADDRESS_CANDIDATES: Final = 20

# Config entry keys
CONF_ADDRESS: Final = "address"
CONF_LOCATION_SOURCE: Final = "location_source"
CONF_MODULES: Final = "modules"
CONF_ZONE: Final = "zone"
CONF_STREET: Final = "street"
CONF_NUMBER: Final = "number"
CONF_COMMUNE: Final = "commune"
CONF_CANDIDATE: Final = "candidate"

# How the location was chosen
SOURCE_ZONE: Final = "zone"
SOURCE_ADDRESS: Final = "address"
SOURCE_MAP: Final = "map"

# Modules. Only the ones already implemented are offered in the config flow.
MODULE_WASTE: Final = "waste"
MODULE_TRANSPORT: Final = "transport"
MODULE_AIR: Final = "air"
MODULE_PARKING: Final = "parking"
MODULE_WORKS: Final = "works"
MODULE_LEZ: Final = "lez"

AVAILABLE_MODULES: Final = [MODULE_WASTE]

# Options of the waste module
CONF_RECYCLING_CENTRE: Final = "recycling_centre"
NEAREST_CENTRE: Final = "nearest"

# Waste categories of the sector dataset. PAV (voluntary drop-off point) means
# there is no door-to-door collection: it gets no entity.
CATEGORY_HOUSEHOLD: Final = "OM"
CATEGORY_RECYCLING: Final = "TRI"
CATEGORY_DROP_OFF: Final = "PAV"
# Translation keys of the known categories; others use a generic name.
CATEGORY_KEYS: Final = {
    CATEGORY_HOUSEHOLD: "household",
    CATEGORY_RECYCLING: "recycling",
}
CATEGORY_ICONS: Final = {
    CATEGORY_HOUSEHOLD: "mdi:trash-can-outline",
    CATEGORY_RECYCLING: "mdi:recycle",
}
# Calendar event titles, by language (a calendar event has no translation key).
CATEGORY_TITLES: Final = {
    "fr": {CATEGORY_HOUSEHOLD: "Ordures ménagères", CATEGORY_RECYCLING: "Tri sélectif"},
    "en": {CATEGORY_HOUSEHOLD: "Household waste", CATEGORY_RECYCLING: "Recycling"},
}

# How far ahead the data is fetched
COLLECTION_DAYS: Final = 366
OPENING_DAYS: Final = 14
# Number of upcoming dates shown in attributes
UPCOMING_DATES: Final = 3
