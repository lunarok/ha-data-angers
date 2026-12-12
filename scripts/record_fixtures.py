"""Record answers of data.angers.fr as test fixtures.

    python scripts/record_fixtures.py            # every fixture
    python scripts/record_fixtures.py pollinarium  # only the ones whose name contains it

The answers are saved in tests/fixtures/<name>.json, exactly as the portal
returns them, so the tests run without network on real data. The queries are
the ones the integration sends. Addresses are public places or streets, never
a contributor's home: the repository is public.

Dated fixtures are relative to the day they are recorded: refresh them all at
once, then set RECORDED_ON in tests/conftest.py to that day.
"""

from __future__ import annotations

from datetime import date, timedelta
import json
import os
from pathlib import Path
import sys
import time
import urllib.parse
import urllib.request

API = "https://data.angers.fr/api/explore/v2.1/catalog/datasets"
# Atmo Data (account needed): set ATMO_DATA_USERNAME and ATMO_DATA_PASSWORD
# to record its answers; they are skipped otherwise.
ATMO_DATA = "https://admindata.atmo-france.org/api"
USER_AGENT = (
    "HomeAssistant-DataAngers-fixtures (+https://github.com/lunarok/ha-data-angers)"
)
FIXTURES = Path(__file__).parents[1] / "tests" / "fixtures"

ADDRESS_FIELDS = (
    "numero_adresse,nom_complet_voie,nom_commune,code_insee_commune,"
    "id_voie_sig,id_voie_fantoir,coordo_geo"
)
SECTOR_FIELDS = (
    "typvoie,libvoie,cat_secteur,id_secteur,icote,num_debut,num_fin,libsecteur"
)

AIR_FIELDS = ",".join(
    ["date", "indice", "valeur", "couleur", "date_modif"]
    + [
        field
        for pollutant in ("pm25", "pm10", "o3", "no2", "so2")
        for field in (
            "sous_indice_03" if pollutant == "o3" else f"sous_indice_{pollutant}",
            f"sous_indice_{pollutant}_valeur",
            f"sous_indice_{pollutant}_couleur",
        )
    ]
)

# Beaucouzé sectors (OM on Thursday, TRI on odd-week Wednesday).
BEAUCOUZE_OM = "20160303164515287294"
BEAUCOUZE_TRI = "20160303164534287319"


def _point(lat: float, lon: float) -> str:
    return f"geom'POINT({lon} {lat})'"


def _nearest(lat: float, lon: float) -> dict[str, str]:
    point = _point(lat, lon)
    return {
        "where": f"within_distance(coordo_geo, {point}, 100m)",
        "select": ADDRESS_FIELDS,
        "order_by": f"distance(coordo_geo, {point})",
        "limit": "1",
    }


def _search(street: str, number: str | None, commune: str | None) -> dict[str, str]:
    clauses = [f'search(nom_complet_voie, "{street}")']
    if number:
        clauses.append(f'numero_adresse = "{number}"')
    if commune:
        clauses.append(f'search(nom_commune, "{commune}")')
    return {
        "where": " and ".join(clauses),
        "select": ADDRESS_FIELDS,
        "order_by": "nom_commune, nom_complet_voie, numero_adresse",
        "limit": "20",
    }


def _sectors(where: str) -> dict[str, str]:
    return {"where": where, "select": SECTOR_FIELDS, "limit": "100"}


def _calendar(sectors: list[str], start: date) -> dict[str, str]:
    ids = ", ".join(f'"{sector}"' for sector in sorted(sectors))
    end = start + timedelta(days=366)
    return {
        "where": (
            f"id_secteur in ({ids}) and date_collecte >= date'{start}'"
            f" and date_collecte < date'{end}'"
        ),
        "select": "id_secteur,date_collecte,exception",
        "order_by": "date_collecte",
        "limit": "100",
    }


def _hours(centre: str, start: date) -> dict[str, str]:
    return {
        "where": (
            f'nom_equipement = "{centre}"'
            f" and jour >= date'{start}'"
            f" and jour < date'{start + timedelta(days=14)}'"
        ),
        "select": "jour,ouvert_on,heure_debut_ouverture,heure_fin_ouverture,nom_equipement",
        "order_by": "jour, heure_debut_ouverture",
        "limit": "100",
    }


def _works(latitude: float, longitude: float, radius: int) -> dict[str, str]:
    return {
        "limit": "100",
        "where": (
            f"endat >= now() and within_distance(geo_point_2d, "
            f"geom'POINT({longitude} {latitude})', {radius}m)"
        ),
        "select": (
            "id,title,description,address,startat,endat,traffic,istramway,"
            "type,geo_point_2d"
        ),
        "order_by": "startat",
    }


DROPOFF_COLUMNS = {
    "glass": "verre",
    "recycling": "tri",
    "household": "ordures_menageres",
    "biowaste": "bio_dechets",
}


def _dropoff(column: str, latitude: float, longitude: float) -> dict[str, str]:
    point = f"geom'POINT({longitude} {latitude})'"
    return {
        "limit": "5",
        "where": f'{column} is not null and {column} != "<null>"',
        "select": f"adresse,nom_commune,{column},point_geo_pav",
        "order_by": f"distance(point_geo_pav, {point})",
    }


def fixtures(today: date) -> dict[str, tuple[str, dict[str, str] | None]]:
    """Name -> (dataset, query parameters, or None for the dataset metadata)."""
    return {
        # Address register ------------------------------------------------
        # Square des Camélias, Beaucouzé (a public square).
        "address_nearest_beaucouze": (
            "ref_loc_adresse",
            _nearest(47.47413785, -0.63732946),
        ),
        # Place de la Tour Eiffel, Paris: outside the territory.
        "address_nearest_outside": ("ref_loc_adresse", _nearest(48.8584, 2.2945)),
        "address_search_single": (
            "ref_loc_adresse",
            _search("camélias", "2", "Beaucouzé"),
        ),
        "address_search_several": (
            "ref_loc_adresse",
            _search("rue du mail", "2", None),
        ),
        "address_search_none": (
            "ref_loc_adresse",
            _search("rue qui n'existe pas", None, None),
        ),
        # Collection sectors ----------------------------------------------
        # One sector per category for the whole street.
        "sectors_beaucouze_camelias": (
            "secteurs-de-collecte-tri-et-plus",
            _sectors('id_voie = "2323" and codinsee = "49020"'),
        ),
        # Even (P) and odd (I) sides, with a gap on the even side (16-20, PAV).
        "sectors_angers_pajotin": (
            "secteurs-de-collecte-tri-et-plus",
            _sectors('id_voie = "1016" and codinsee = "49007"'),
        ),
        # A second OM sector for exceptional days, with an empty side (icote).
        "sectors_angers_marechal_juin": (
            "secteurs-de-collecte-tri-et-plus",
            _sectors('id_voie = "747" and codinsee = "49007"'),
        ),
        # A street without id_voie: found by its name within the commune.
        "sectors_angers_tournebelles_by_name": (
            "secteurs-de-collecte-tri-et-plus",
            _sectors(
                'codinsee = "49007" and id_voie is null'
                ' and libvoie in ("DES TOURNEBELLES", "TOURNEBELLES")'
            ),
        ),
        # Collection calendar ---------------------------------------------
        "calendar_beaucouze": (
            "calendrier-tri-et-plus",
            _calendar([BEAUCOUZE_OM, BEAUCOUZE_TRI], today),
        ),
        # Regular OM and TRI sectors, plus a separate OM sector for holidays.
        "calendar_angers_marechal_juin": (
            "calendrier-tri-et-plus",
            _calendar(
                [
                    "20160211112614566486",
                    "20160211112654566512",
                    "20241231142554607297",
                ],
                today,
            ),
        ),
        # Recycling centres -----------------------------------------------
        "recycling_centres": (
            "decheterie-angers-loire-metropole",
            {
                "select": "id_decheterie,nom_decheterie,adresse_decheterie,telephone_decheterie,point_geo",
                "limit": "100",
            },
        ),
        # Closest to Square des Camélias, then one chosen in the options.
        "recycling_hours_sauloup": (
            "decheterie_horaires",
            _hours("Sauloup (Saint-Jean-de-Linières)", today),
        ),
        "recycling_hours_brunelleries": (
            "decheterie_horaires",
            _hours("Brunelleries (Bouchemaine)", today),
        ),
        # Air quality and pollen --------------------------------------------
        # Beaucouzé (49020): today and tomorrow (the dataset has no J+2).
        "air_beaucouze": (
            "dataairplqualiteairangers",
            {
                "where": f"code_insee_commune = 49020 and date >= date'{today}'",
                "select": AIR_FIELDS,
                "order_by": "date",
                "limit": "10",
            },
        ),
        "pollinarium": (
            "pollinarium-sentinelle-angers",
            {
                "select": "name,latin_name,group,state,value",
                "order_by": "name",
                "limit": "100",
            },
        ),
        # Pollen index of Beaucouzé (Atmo Data): today and the next 2 days.
        # The first version of this fixture was taken from the open WFS layer
        # ind_pol of Atmo France (same data and fields), before an account
        # was available.
        "atmo_pollens_beaucouze": (
            "atmo:/v2/data/indices/pollens",
            {
                "format": "geojson",
                "code_zone": "49020",
                "date_historique": str(today),
                "date": str(today + timedelta(days=2)),
                "with_geom": "false",
            },
        ),
        "atmo_episodes_49": (
            "atmo:/v2/data/episodes/3jours",
            {"format": "geojson", "code_zone": "49"},
        ),
        # Metadata of the dataset (None: not a records query): last change.
        "pollinarium_dataset": ("pollinarium-sentinelle-angers", None),
        "air_dataset": ("dataairplqualiteairangers", None),
        # Irigo public transport: addresses of the GTFS and GTFS-RT feeds.
        # The feeds themselves are recorded by scripts/record_irigo_fixtures.py.
        "irigo_feeds": (
            "angers-loire-metropole-horaires-reseau-irigo-gtfs-rt",
            {"select": "description,url", "limit": "20"},
        ),
        # Car parks: live free spaces, their descriptions, last change.
        "parking_spaces": (
            "parking-angers",
            {"select": "nom,disponible", "limit": "100"},
        ),
        "parking_info": (
            "angers_stationnement",
            {
                "select": (
                    "id,nom,adresse,url,gratuit,nb_places,nb_pmr,"
                    "nb_voitures_electriques,hauteur_max,xlong,ylat,tarif_1h,"
                    "tarif_2h,tarif_24h,type_ouvrage,info"
                ),
                "limit": "100",
            },
        ),
        "parking_dataset": ("parking-angers", None),
        # Works not over yet: around the place (none in Beaucouzé, outside
        # the City of Angers) and around a zone at place du Ralliement.
        "works_place": ("info-travaux", _works(47.47413785, -0.63732946, 1000)),
        "works_ralliement": ("info-travaux", _works(47.4712, -0.5518, 1000)),
        # Drop-off points closest to the square des Camélias, Beaucouzé.
        **{
            f"dropoff_{kind}": (
                "point-apport-volontaire-dechets",
                _dropoff(column, 47.47413785, -0.63732946),
            )
            for kind, column in DROPOFF_COLUMNS.items()
        },
        "dropoff_textile": (
            "points-dapport-volontaire-textile",
            {
                "limit": "5",
                "select": "adresse,nom_com,collecteur,geo_point_2d",
                "order_by": (
                    "distance(geo_point_2d, geom'POINT(-0.63732946 47.47413785)')"
                ),
            },
        ),
        # Sorting guide ("Où jeter ?"), two pages.
        "sorting_guide_1": ("nomenclature-des-dechets", {"limit": "100"}),
        "sorting_guide_2": (
            "nomenclature-des-dechets",
            {"limit": "100", "offset": "100"},
        ),
    }


def fetch(dataset: str, params: dict[str, str] | None) -> dict:
    """Return the answer of the portal, retrying on network errors."""
    if dataset.startswith("atmo:"):
        return _fetch_atmo(dataset.removeprefix("atmo:"), params or {})
    if params is None:
        url = f"{API}/{dataset}"
    else:
        url = f"{API}/{dataset}/records?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable")


def _fetch_atmo(path: str, params: dict[str, str]) -> dict:
    """GET a route of Atmo Data, logging in with the account of the env."""
    login = urllib.request.Request(
        f"{ATMO_DATA}/login",
        data=json.dumps(
            {
                "username": os.environ["ATMO_DATA_USERNAME"],
                "password": os.environ["ATMO_DATA_PASSWORD"],
            }
        ).encode(),
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(login, timeout=30) as response:
        token = json.load(response)["token"]
    request = urllib.request.Request(
        f"{ATMO_DATA}{path}?{urllib.parse.urlencode(params)}",
        headers={"User-Agent": USER_AGENT, "Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    """Record the fixtures whose name contains the optional argument."""
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for name, (dataset, params) in fixtures(date.today()).items():
        if wanted not in name:
            continue
        if dataset.startswith("atmo:") and "ATMO_DATA_USERNAME" not in os.environ:
            print(f"{name}: skipped (no Atmo Data account in the environment)")
            continue
        payload = fetch(dataset, params)
        path = FIXTURES / f"{name}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n")
        print(f"{name}: {payload.get('total_count')} records")
        time.sleep(1)


if __name__ == "__main__":
    main()
