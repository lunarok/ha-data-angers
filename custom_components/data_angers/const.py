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
