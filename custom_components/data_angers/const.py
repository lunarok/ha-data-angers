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
DATASET_AIR_QUALITY: Final = "dataairplqualiteairangers"
DATASET_POLLINARIUM: Final = "pollinarium-sentinelle-angers"
DATASET_IRIGO_FEEDS: Final = "angers-loire-metropole-horaires-reseau-irigo-gtfs-rt"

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
# Irigo stops are subentries, added with their own button: no checkbox.
# The value stays for entries created with 0.4.0.
MODULE_TRANSPORT: Final = "transport"
MODULE_AIR: Final = "air"
MODULE_PARKING: Final = "parking"
MODULE_WORKS: Final = "works"
MODULE_DROPOFF: Final = "dropoff"
MODULE_LEZ: Final = "lez"

MODULE_POLLEN: Final = "pollen"
# Pollution episodes (Atmo Data): entities of the air quality device.
MODULE_EPISODES: Final = "episodes"

AVAILABLE_MODULES: Final = [
    MODULE_WASTE,
    MODULE_DROPOFF,
    MODULE_AIR,
    MODULE_EPISODES,
    MODULE_POLLEN,
]
# Modules that need an Atmo Data account.
ATMO_DATA_MODULES: Final = [MODULE_EPISODES, MODULE_POLLEN]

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

# Options of the pollen module: pollen species (latin names) whose binary sensor
# is enabled.
CONF_POLLEN_SPECIES: Final = "pollen_species"

# Atmo Data, the API of Atmo France (data of the regional AASQA, here Air Pays
# de la Loire). Free account; a JWT token valid 24 hours.
ATMO_DATA_URL: Final = "https://admindata.atmo-france.org/api"
ATMO_TOKEN_LIFETIME: Final = 23 * 3600
# Pollen index levels, by numeric value. 0 means "unavailable": no state.
POLLEN_LEVELS: Final = {
    1: "very_low",
    2: "low",
    3: "moderate",
    4: "high",
    5: "very_high",
    6: "extremely_high",
}
# Taxa of the pollen index: key -> field suffix of the layer (code_*, conc_*).
POLLEN_TAXA: Final = {
    "alder": "aul",
    "birch": "boul",
    "grass": "gram",
    "mugwort": "arm",
    "ragweed": "ambr",
    "olive": "oliv",
}
# Latin names of pollen_resp (taxa responsible for the index) -> taxon key.
POLLEN_RESPONSIBLE: Final = {
    "ALNUS": "alder",
    "BETULA": "birch",
    "GRAMINEE": "grass",
    "ARTEMISI": "mugwort",
    "AMBROSIA": "ragweed",
    "OLEA": "olive",
}

# Air quality index levels (arrêté du 10 juillet 2020), by numeric value.
# 0 means "unavailable": no state.
AIR_LEVELS: Final = {
    1: "good",
    2: "medium",
    3: "degraded",
    4: "poor",
    5: "very_poor",
    6: "extremely_poor",
    7: "event",
}
# French labels of the dataset, for rows without a numeric value.
AIR_LABELS: Final = {
    "bon": "good",
    "moyen": "medium",
    "degrade": "degraded",
    "mauvais": "poor",
    "tres mauvais": "very_poor",
    "extremement mauvais": "extremely_poor",
    "evenement": "event",
}
# Pollutants of the index, in display order.
POLLUTANTS: Final = ["pm25", "pm10", "o3", "no2", "so2"]
# Number of days of forecast kept (today and tomorrow).
AIR_DAYS: Final = 2

# Prefectoral pollution procedures (Atmo Data "etat"), from none to the worst.
EPISODE_LEVELS: Final = {
    "PAS DE DEPASSEMENT": "none",
    "INFORMATION ET RECOMMANDATION": "information",
    "ALERTE SUR PERSISTANCE": "alert_persistence",
    "ALERTE": "alert",
}
EPISODE_RANK: Final = {
    level: rank for rank, level in enumerate(EPISODE_LEVELS.values())
}
# Pollutant labels of the AASQA (slugified "lib_pol") -> pollutant keys.
EPISODE_POLLUTANTS: Final = {
    "ozone": "o3",
    "o3": "o3",
    "particules_pm10": "pm10",
    "pm10": "pm10",
    "particules_pm2_5": "pm25",
    "pm2_5": "pm25",
    "dioxyde_d_azote": "no2",
    "no2": "no2",
    "dioxyde_de_soufre": "so2",
    "so2": "so2",
}
POLLEN_CONCENTRATION_UNIT: Final = "grains/m³"
# Irigo public transport ------------------------------------------------------
# Feeds of the Irigo network. Their addresses are read from the dataset
# DATASET_IRIGO_FEEDS (key: words of its "description" field); these are the
# fallbacks.
FEED_GTFS: Final = "gtfs"
FEED_TRIP_UPDATES: Final = "trip_updates"
FEED_ALERTS: Final = "alerts"
FEED_VEHICLES: Final = "vehicle_positions"
IRIGO_FEEDS: Final = {
    FEED_GTFS: "https://chouette.enroute.mobi/api/v1/datas/Irigo/gtfs.zip",
    FEED_TRIP_UPDATES: "https://ara-api.enroute.mobi/irigo/gtfs/trip-updates",
    FEED_ALERTS: "https://notify.ratpdev.com/api/networks/RD%20ANGERS/alerts/gtfsrt",
    FEED_VEHICLES: "https://ara-api.enroute.mobi/irigo/gtfs/vehicle-positions",
}
# Words of the dataset description identifying each feed.
IRIGO_FEED_WORDS: Final = {
    FEED_TRIP_UPDATES: "trip updates",
    FEED_ALERTS: "alerts",
    FEED_VEHICLES: "vehicle positions",
}
# Download of the GTFS zip file (a few MB).
GTFS_TIMEOUT: Final = 120
# Subentry type of a followed stop, and its data.
SUBENTRY_STOP: Final = "stop"
CONF_STOP_NAME: Final = "stop_name"
CONF_STOP_IDS: Final = "stop_ids"
CONF_LINES: Final = "lines"
CONF_SEARCH: Final = "search"
CONF_STOP: Final = "stop"
# Stops offered around the location when no name is typed.
NEAREST_STOPS: Final = 15
# Departures kept in the attributes: per line, and for the whole stop.
LINE_DEPARTURES: Final = 3
STOP_DEPARTURES: Final = 10
# Alerts starting within this many days are listed as upcoming.
UPCOMING_ALERT_DAYS: Final = 7

# Devices of a place -------------------------------------------------------
# Since 0.5.0 each device of a place is a subentry of type "device", added
# with one button; its kind is chosen in a menu. Waste, air quality and pollen
# exist once per place, Irigo stops as many times as wanted.
SUBENTRY_DEVICE: Final = "device"
CONF_KIND: Final = "kind"
KIND_WASTE: Final = "waste"
KIND_AIR: Final = "air"
KIND_POLLEN: Final = "pollen"
KIND_STOP: Final = "stop"
KIND_DROPOFF: Final = "dropoff"
SINGLE_KINDS: Final = [KIND_WASTE, KIND_DROPOFF, KIND_AIR, KIND_POLLEN]
# Options of the air quality device: the index, the pollution episodes.
CONF_AIR_INDEX: Final = "air_index"
CONF_EPISODES: Final = "episodes"
# Stable key of an Irigo stop in its unique ids (the subentry id of 0.4.x).
CONF_UID: Final = "uid"
# Subentry titles, by language (a subentry title has no translation key).
KIND_TITLES: Final = {
    "fr": {
        KIND_WASTE: "Déchets",
        KIND_AIR: "Qualité de l'air",
        KIND_POLLEN: "Pollen",
        "dropoff": "Points d'apport",
        "works": "Travaux",
    },
    "en": {
        KIND_WASTE: "Waste",
        KIND_AIR: "Air quality",
        KIND_POLLEN: "Pollen",
        "dropoff": "Drop-off points",
        "works": "Roadworks",
    },
}

# Car parks (0.6): live free spaces (ALTER, every minute) and the description
# of each car park (capacity, address, prices). The live names are technical
# ones; they are matched with the descriptions by name, plus these aliases.
DATASET_PARKING_SPACES: Final = "parking-angers"
DATASET_PARKING_INFO: Final = "angers_stationnement"
KIND_PARKING: Final = "parking"
CONF_PARKING: Final = "parking"
PARKING_ALIASES: Final = {
    # Place de la République: the car park of the Halles.
    "republique": "49007-P-003",
}

# Roadworks (0.7): works and events of the City of Angers (Info Travaux).
DATASET_WORKS: Final = "info-travaux"
KIND_WORKS: Final = "works"
CONF_RADIUS: Final = "radius"
CONF_CENTRE: Final = "centre"
DEFAULT_WORKS_RADIUS: Final = 1000
UPCOMING_WORKS_DAYS: Final = 7
EVENT_NEW_WORKS: Final = "data_angers_new_works"

# Drop-off points (1.0) and the sorting guide ("Où jeter ?").
DATASET_DROPOFF: Final = "point-apport-volontaire-dechets"
DATASET_TEXTILE: Final = "points-dapport-volontaire-textile"
DATASET_SORTING_GUIDE: Final = "nomenclature-des-dechets"
# Type of drop-off point -> column of DATASET_DROPOFF (textile: own dataset).
DROPOFF_FIELDS: Final = {
    "glass": "verre",
    "recycling": "tri",
    "household": "ordures_menageres",
    "biowaste": "bio_dechets",
}
DROPOFF_TYPES: Final = [*DROPOFF_FIELDS, "textile"]
SERVICE_WHERE_TO_DISPOSE: Final = "where_to_dispose"
