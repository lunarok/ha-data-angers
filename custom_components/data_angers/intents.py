"""Intents of Data Angers, for Assist (sentences) and LLM agents (tools).

Each intent answers from the entities of the loaded places, in the language
of the request: where to dispose of a waste, next collections, next Irigo
departures, free car park spaces, roadworks, air quality and pollen.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    intent,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from .api import DataAngersClient, DataAngersError
from .const import DOMAIN
from .dropoff import async_sorting_guide, nearest_for, normalise, search

INTENT_WHERE_TO_DISPOSE = "DataAngersWhereToDispose"
INTENT_NEXT_COLLECTION = "DataAngersNextCollection"
INTENT_NEXT_DEPARTURE = "DataAngersNextDeparture"
INTENT_PARKING = "DataAngersParking"
INTENT_WORKS = "DataAngersWorks"
INTENT_AIR_POLLEN = "DataAngersAirPollen"

SLOT_WASTE = "waste"
SLOT_NAME = "name"

TEXT: dict[str, dict[str, str]] = {
    "fr": {
        "not_found": "Je ne trouve pas « {query} » dans le guide du tri d'Angers Loire Métropole.",
        "goes": "{product} : {destinations}.",
        "or": " ou ",
        "nearest": " La borne la plus proche est {address}, à {distance}.",
        "centre": " Déchèterie : {name}.",
        "tip": " Conseil : {tip}",
        "guide_error": "Le guide du tri n'a pas pu être lu. Réessayez plus tard.",
        "no_device": "Aucun appareil {kind} n'est configuré dans Data Angers.",
        "no_match": "Aucun appareil {kind} ne correspond à « {name} ».",
        "kind_waste": "Déchets",
        "kind_stop": "Arrêt Irigo",
        "kind_parking": "Parking",
        "kind_works": "Travaux",
        "kind_air": "Qualité de l'air ou Pollen",
        "collection": "{name} : {day}.",
        "no_collection": "{name} : aucune date connue.",
        "today": "aujourd'hui",
        "tomorrow": "demain",
        "departures": "{stop} : {list}.",
        "departure": "ligne {line} vers {destination} {when}",
        "in_minutes": "dans {n} min",
        "now": "maintenant",
        "at": "à {time}",
        "no_departure": "{stop} : aucun passage prévu.",
        "parking": "{name} : {free} places libres.",
        "parking_full": "{name} : complet.",
        "unavailable": "{name} : pas de données pour l'instant.",
        "works": "{name} : {count} chantiers en cours, {soon} dans les 7 jours.",
        "works_traffic": " La circulation est perturbée.",
        "air_today": "Qualité de l'air aujourd'hui : {level}.",
        "air_tomorrow": " Demain : {level}.",
        "pollen_today": " Pollen aujourd'hui : {level}.",
        "pollen_alert": " Alerte pollen en cours.",
        "episode": " Un épisode de pollution est en cours.",
        "and": " et ",
    },
    "en": {
        "not_found": 'I cannot find "{query}" in the sorting guide of Angers Loire Métropole.',
        "goes": "{product}: {destinations}.",
        "or": " or ",
        "nearest": " The closest bin is {address}, {distance} away.",
        "centre": " Recycling centre: {name}.",
        "tip": " Tip (in French): {tip}",
        "guide_error": "The sorting guide could not be read. Try again later.",
        "no_device": "No {kind} device is set up in Data Angers.",
        "no_match": 'No {kind} device matches "{name}".',
        "kind_waste": "Waste",
        "kind_stop": "Irigo stop",
        "kind_parking": "Car park",
        "kind_works": "Roadworks",
        "kind_air": "Air quality or Pollen",
        "collection": "{name}: {day}.",
        "no_collection": "{name}: no date known.",
        "today": "today",
        "tomorrow": "tomorrow",
        "departures": "{stop}: {list}.",
        "departure": "line {line} to {destination} {when}",
        "in_minutes": "in {n} min",
        "now": "now",
        "at": "at {time}",
        "no_departure": "{stop}: no departure planned.",
        "parking": "{name}: {free} free spaces.",
        "parking_full": "{name}: full.",
        "unavailable": "{name}: no data for now.",
        "works": "{name}: {count} works in progress, {soon} within 7 days.",
        "works_traffic": " Traffic is disrupted.",
        "air_today": "Air quality today: {level}.",
        "air_tomorrow": " Tomorrow: {level}.",
        "pollen_today": " Pollen today: {level}.",
        "pollen_alert": " A pollen alert is in progress.",
        "episode": " A pollution episode is in progress.",
        "and": " and ",
    },
}

# Destinations of the sorting guide, as said in an answer.
DESTINATION_WORDS = {
    "fr": {
        "recycling": "le bac ou la borne de tri",
        "glass": "la borne à verre",
        "biowaste": "la borne à biodéchets",
        "compost": "le composteur",
        "household": "les ordures ménagères",
        "recycling_centre": "la déchèterie",
        "shops": "les magasins de la grande distribution",
        "associations": "les associations",
        "pharmacy": "la pharmacie",
        "optician": "l'opticien",
        "firewood": "le bois de chauffage",
        "garage": "le garagiste",
        "specialist": "une entreprise spécialisée",
        "textile": "la borne textile",
    },
    "en": {
        "recycling": "the recycling bin",
        "glass": "the glass bin",
        "biowaste": "the food waste bin",
        "compost": "the compost",
        "household": "household waste",
        "recycling_centre": "the recycling centre",
        "shops": "supermarkets",
        "associations": "charities",
        "pharmacy": "the pharmacy",
        "optician": "the optician",
        "firewood": "firewood",
        "garage": "a garage",
        "specialist": "a specialist company",
        "textile": "the textile bin",
    },
}

_DAYS = {
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "en": [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ],
}
_MONTHS = {
    "fr": [
        "janvier",
        "février",
        "mars",
        "avril",
        "mai",
        "juin",
        "juillet",
        "août",
        "septembre",
        "octobre",
        "novembre",
        "décembre",
    ],
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
}


def _language(hass: HomeAssistant, intent_obj: intent.Intent) -> str:
    language = intent_obj.language or hass.config.language or "en"
    return "fr" if language.startswith("fr") else "en"


def _distance(metres: float) -> str:
    if metres < 1000:
        return f"{round(metres)} m"
    return f"{metres / 1000:.1f} km"


def say_day(day: date, language: str) -> str:
    """ "aujourd'hui", "demain", or "jeudi 17 décembre"."""
    today = dt_util.now().date()
    if day == today:
        return TEXT[language]["today"]
    if (day - today).days == 1:
        return TEXT[language]["tomorrow"]
    weekday = _DAYS[language][day.weekday()]
    month = _MONTHS[language][day.month - 1]
    if language == "fr":
        return f"{weekday} {day.day} {month}"
    return f"{weekday} {month} {day.day}"


def _when(iso: str | None, language: str) -> str:
    if not iso:
        return ""
    when = dt_util.parse_datetime(iso)
    if when is None:
        return ""
    minutes = int((when - dt_util.utcnow()).total_seconds() // 60)
    if minutes < 1:
        return TEXT[language]["now"]
    if minutes < 60:
        return TEXT[language]["in_minutes"].format(n=minutes)
    return TEXT[language]["at"].format(time=dt_util.as_local(when).strftime("%H:%M"))


def _loaded_entries(hass: HomeAssistant) -> list[Any]:
    return [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]


def _states(
    hass: HomeAssistant, domain: str, keys: set[str]
) -> list[tuple[str, State]]:
    """(device name, state) of the entities with these translation keys."""
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    found = []
    for entry in _loaded_entries(hass):
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
            if entity.domain != domain or entity.translation_key not in keys:
                continue
            state = hass.states.get(entity.entity_id)
            if state is None:
                continue
            device = devices.async_get(entity.device_id) if entity.device_id else None
            name = (device.name_by_user or device.name) if device else None
            found.append((name or state.name, state))
    return found


def _short_name(device: str, state: State) -> str:
    """Entity name without the device name in front."""
    name = state.name
    if name.lower().startswith(device.lower()):
        name = name[len(device) :].strip()
    return name[:1].upper() + name[1:] if name else device


def _filter(
    found: list[tuple[str, State]], wanted: str | None
) -> list[tuple[str, State]]:
    if not wanted:
        return found
    words = normalise(wanted).split()
    return [
        (name, state)
        for name, state in found
        if all(w in normalise(f"{name} {state.name}") for w in words)
    ]


def _unavailable(state: State) -> bool:
    return state.state in ("unavailable", "unknown")


class DataAngersIntentHandler(intent.IntentHandler):
    """Base: answers with a sentence in the language of the request."""

    platforms = None

    def _answer(self, intent_obj: intent.Intent, speech: str) -> intent.IntentResponse:
        response = intent_obj.create_response()
        response.async_set_speech(speech)
        return response

    def _missing(
        self, intent_obj: intent.Intent, language: str, kind: str, name: str | None
    ) -> intent.IntentResponse:
        text = TEXT[language]
        label = text[f"kind_{kind}"]
        speech = (
            text["no_match"].format(kind=label, name=name)
            if name
            else text["no_device"].format(kind=label)
        )
        return self._answer(intent_obj, speech)


class WhereToDisposeIntent(DataAngersIntentHandler):
    """Where does a waste go."""

    intent_type = INTENT_WHERE_TO_DISPOSE
    description = (
        "Tells where to dispose of a waste in Angers Loire Métropole (sorting "
        "guide) and the closest drop-off bin. The waste name must be in French, "
        "for example 'bouteille en verre', 'pile', 'carton pizza'."
    )

    @property
    def slot_schema(self) -> dict | None:
        """Slots of the intent."""
        return {vol.Required(SLOT_WASTE): cv.string}

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Search the sorting guide."""
        hass = intent_obj.hass
        language = _language(hass, intent_obj)
        text = TEXT[language]
        query = str(intent_obj.slots[SLOT_WASTE]["value"]).strip()
        client = DataAngersClient(async_get_clientsession(hass))
        try:
            items = await async_sorting_guide(hass, client)
        except DataAngersError:
            return self._answer(intent_obj, text["guide_error"])
        found = search(items, query, 1)
        if not found:
            return self._answer(intent_obj, text["not_found"].format(query=query))
        item = found[0]
        words = DESTINATION_WORDS[language]
        destinations = (
            text["or"].join(words.get(key, key) for key in item.destinations)
            or item.destination
        )
        speech = text["goes"].format(product=item.product, destinations=destinations)
        points = None
        centre = None
        for entry in _loaded_entries(hass):
            data = entry.runtime_data
            if points is None and data.dropoff and data.dropoff.data:
                points = data.dropoff.data
            if centre is None and data.recycling and data.recycling.data:
                centre = data.recycling.data.centre.name
        if nearest := nearest_for(points, item):
            speech += text["nearest"].format(
                address=nearest["address"], distance=_distance(nearest["distance"])
            )
        if centre and "recycling_centre" in item.destinations:
            speech += text["centre"].format(name=centre)
        if item.tip:
            speech += text["tip"].format(tip=item.tip.rstrip(".") + ".")
        return self._answer(intent_obj, speech)


class NextCollectionIntent(DataAngersIntentHandler):
    """When are the bins collected."""

    intent_type = INTENT_NEXT_COLLECTION
    description = (
        "Gives the next waste collection days (household waste, recycling…) of "
        "the Data Angers places. Optional 'waste' filters on a kind of bin."
    )

    @property
    def slot_schema(self) -> dict | None:
        """Slots of the intent."""
        return {vol.Optional(SLOT_WASTE): cv.string}

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Next collection of each bin."""
        hass = intent_obj.hass
        language = _language(hass, intent_obj)
        text = TEXT[language]
        wanted = intent_obj.slots.get(SLOT_WASTE, {}).get("value")
        found = _states(
            hass,
            "sensor",
            {
                "next_collection_household",
                "next_collection_recycling",
                "next_collection_other",
            },
        )
        if not found:
            return self._missing(intent_obj, language, "waste", None)
        selected = _filter(found, wanted) or found
        parts = []
        for device, state in selected:
            name = _short_name(device, state)
            day = dt_util.parse_date(state.state) if not _unavailable(state) else None
            if day is None:
                parts.append(text["no_collection"].format(name=name))
            else:
                parts.append(
                    text["collection"].format(name=name, day=say_day(day, language))
                )
        return self._answer(intent_obj, " ".join(parts))


class NextDepartureIntent(DataAngersIntentHandler):
    """Next buses and trams at the followed stops."""

    intent_type = INTENT_NEXT_DEPARTURE
    description = (
        "Gives the next Irigo bus and tram departures, in real time when "
        "available, at the stops followed in Data Angers. Optional 'name' is "
        "the stop."
    )

    @property
    def slot_schema(self) -> dict | None:
        """Slots of the intent."""
        return {vol.Optional(SLOT_NAME): cv.string}

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Three next departures per stop."""
        hass = intent_obj.hass
        language = _language(hass, intent_obj)
        text = TEXT[language]
        wanted = intent_obj.slots.get(SLOT_NAME, {}).get("value")
        found = _states(hass, "sensor", {"next_departure"})
        if not found:
            return self._missing(intent_obj, language, "stop", None)
        selected = _filter(found, wanted)
        if not selected:
            return self._missing(intent_obj, language, "stop", wanted)
        parts = []
        for device, state in selected:
            departures = (state.attributes.get("departures") or [])[:3]
            if not departures:
                parts.append(text["no_departure"].format(stop=device))
                continue
            listed = ", ".join(
                text["departure"].format(
                    line=d.get("line", ""),
                    destination=d.get("destination", ""),
                    when=_when(d.get("time"), language),
                )
                for d in departures
            )
            parts.append(text["departures"].format(stop=device, list=listed))
        return self._answer(intent_obj, " ".join(parts))


class ParkingIntent(DataAngersIntentHandler):
    """Free spaces of the followed car parks."""

    intent_type = INTENT_PARKING
    description = (
        "Gives the free spaces, in real time, of the Angers car parks followed "
        "in Data Angers. Optional 'name' is the car park."
    )

    @property
    def slot_schema(self) -> dict | None:
        """Slots of the intent."""
        return {vol.Optional(SLOT_NAME): cv.string}

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Free spaces per car park."""
        hass = intent_obj.hass
        language = _language(hass, intent_obj)
        text = TEXT[language]
        wanted = intent_obj.slots.get(SLOT_NAME, {}).get("value")
        found = _states(hass, "sensor", {"parking_free"})
        if not found:
            return self._missing(intent_obj, language, "parking", None)
        selected = _filter(found, wanted)
        if not selected:
            return self._missing(intent_obj, language, "parking", wanted)
        parts = []
        for device, state in selected:
            if _unavailable(state):
                parts.append(text["unavailable"].format(name=device))
            elif state.state in ("0", "0.0"):
                parts.append(text["parking_full"].format(name=device))
            else:
                parts.append(text["parking"].format(name=device, free=state.state))
        return self._answer(intent_obj, " ".join(parts))


class WorksIntent(DataAngersIntentHandler):
    """Roadworks around the place or the followed zones."""

    intent_type = INTENT_WORKS
    description = (
        "Tells how many roadworks of the City of Angers are in progress or "
        "starting within 7 days around the followed places and zones, and "
        "whether traffic is disrupted."
    )

    @property
    def slot_schema(self) -> dict | None:
        """Slots of the intent."""
        return {vol.Optional(SLOT_NAME): cv.string}

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Works per Roadworks device."""
        hass = intent_obj.hass
        language = _language(hass, intent_obj)
        text = TEXT[language]
        wanted = intent_obj.slots.get(SLOT_NAME, {}).get("value")
        current = _filter(_states(hass, "sensor", {"works_in_progress"}), wanted)
        if not current:
            return self._missing(intent_obj, language, "works", wanted)
        soon = dict(_states(hass, "sensor", {"works_upcoming"}))
        traffic = dict(_states(hass, "binary_sensor", {"works_traffic"}))
        parts = []
        for device, state in current:
            if _unavailable(state):
                parts.append(text["unavailable"].format(name=device))
                continue
            upcoming = soon.get(device)
            sentence = text["works"].format(
                name=device,
                count=state.state,
                soon=upcoming.state if upcoming and not _unavailable(upcoming) else 0,
            )
            disrupted = traffic.get(device)
            if disrupted and disrupted.state == "on":
                sentence += text["works_traffic"]
            parts.append(sentence)
        return self._answer(intent_obj, " ".join(parts))


class AirPollenIntent(DataAngersIntentHandler):
    """Air quality and pollen of the place."""

    intent_type = INTENT_AIR_POLLEN
    description = (
        "Gives the air quality index of today and tomorrow, the pollen index "
        "and the pollen and pollution alerts of the Data Angers place."
    )

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Air quality, then pollen."""
        hass = intent_obj.hass
        language = _language(hass, intent_obj)
        text = TEXT[language]
        translations = await async_get_translations(
            hass, intent_obj.language or hass.config.language, "entity", {DOMAIN}
        )

        def level(key: str) -> str | None:
            found = [s for _, s in _states(hass, "sensor", {key})]
            if not found or _unavailable(found[0]):
                return None
            label = f"component.{DOMAIN}.entity.sensor.{key}.state.{found[0].state}"
            return translations.get(label, found[0].state).lower()

        def is_on(key: str) -> bool:
            return any(
                s.state == "on" for _, s in _states(hass, "binary_sensor", {key})
            )

        speech = ""
        if today := level("air_quality"):
            speech += text["air_today"].format(level=today)
            if tomorrow := level("air_quality_tomorrow"):
                speech += text["air_tomorrow"].format(level=tomorrow)
        if is_on("pollution_episode"):
            speech += text["episode"]
        if pollen := level("pollen_index"):
            speech += text["pollen_today"].format(level=pollen)
        if is_on("pollen_alert"):
            speech += text["pollen_alert"]
        if not speech:
            return self._missing(intent_obj, language, "air", None)
        return self._answer(intent_obj, speech.strip())


HANDLERS: list[type[DataAngersIntentHandler]] = [
    WhereToDisposeIntent,
    NextCollectionIntent,
    NextDepartureIntent,
    ParkingIntent,
    WorksIntent,
    AirPollenIntent,
]


@callback
def async_setup_intents(hass: HomeAssistant) -> None:
    """Register the intents, once."""
    for handler in HANDLERS:
        intent.async_register(hass, handler())
