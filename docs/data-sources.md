# Data sources: what the portal really returns

*Français : [data-sources.fr.md](data-sources.fr.md)*

Checked on data.angers.fr (Opendatasoft Explore v2.1) on 12 December 2026. The
answers are recorded in [`tests/fixtures`](../tests/fixtures) by
[`scripts/record_fixtures.py`](../scripts/record_fixtures.py); the tests only
answer the exact queries recorded there.

## Address register (`ref_loc_adresse`)

- `numero_adresse`, `code_insee_commune` and `id_voie_sig` are **integers**;
  `id_voie_fantoir` is a 4-character string (`"0005"`). The integration stores
  them all as text.
- The number can carry a suffix in `suffixe_adresse` (`BIS`, `A`…); 6,923
  addresses have one.
- `search()` ignores accents and case, and also matches parts of words:
  `rue du mail` finds *Rue du Grand Maillet* and *Rue Maillé*.
- Names are upper case without accents (`SQUARE DES CAMELIAS`, `BEAUCOUZE`);
  accented versions exist in `nom_complet_voie_accentue` and `nom_commune_accentue`.

## Collection sectors (`secteurs-de-collecte-tri-et-plus`)

- **`id_voie` is the register's `id_voie_sig`**, stored as text (`"2323"` ↔
  `2323`). Not FANTOIR. It is unique to one commune.
- 1,405 rows of 21,347 have no `id_voie` (mostly outside Angers): match them
  on `typvoie + " " + libvoie` = `nom_complet_voie`, within the commune
  (`codinsee`).
- Categories (`cat_secteur`): `OM` (household waste), `TRI` (sorting) and
  `PAV` (voluntary drop-off point: the street has no door-to-door collection).
- `icote`: `T` both sides, `P` even numbers, `I` odd numbers, and twice empty
  (treat as `T`). `num_debut`/`num_fin` are text, `0`–`9999` for a whole street.
  A street can be split, with gaps covered by another category: Rue Marcel
  Pajotin has OM/TRI on odd numbers, even numbers 0–14 and 22+, and PAV for 16–20.
- A street can have **two sectors in one category**: some Angers streets have
  an `OM EXCEPTION` sector for holiday weeks. Collection dates must be merged
  per category, not taken from one sector.

## Collection calendar (`calendrier-tri-et-plus`)

- Only future dates, from today to the end of next year (5,006 rows).
- `date_collecte` is a date (`"2026-12-17"`); compare it with `date'YYYY-MM-DD'`.
- `exception = "O"` marks a holiday shift. It **replaces** the usual day (the
  Thursday is absent when the Friday is marked), so every date is kept as is.
- Exceptions use either the regular sector id (Beaucouzé) or the separate
  `OM EXCEPTION` sector above (Angers).
- A PAV sector can have a lone date (1 January), apparently not a real collection: PAV is not shown as a collection.

## Recycling centres (`decheterie-angers-loire-metropole`, `decheterie_horaires`)

- 10 centres; `id_decheterie`, `nom_decheterie`, `point_geo`.
- The hours dataset has **one row per day and opening slot** (`jour` is a date),
  from January 2026 to September 2027. Days without rows are closed;
  `ouvert_on = "N"` marks a closing (181 rows). Times are local.
- The two datasets are linked by name (`nom_equipement` = `nom_decheterie`).

## Air quality (`dataairplqualiteairangers`)

- One row per commune of the metropolis (29) and per day, from February 2024,
  published by Air Pays de la Loire. `code_insee_commune` is an **integer**.
- Only **today and tomorrow** are forecast (the description mentions J+2, but the
  portal stops at tomorrow; Air Pays de la Loire's own API, `data.airpl.org`, has
  J+2). The portal copy is refreshed about once a day (07:50 UTC on 12/12/2026).
- `indice` is a lower-case French label (`bon`, `moyen`, `dégradé`, `mauvais`…),
  `valeur` 1 to 6 and `couleur` the official colour. Since 2024 only levels 1 to
  4 occur. The ozone label field is spelt **`sous_indice_03`** (zero), its value
  `sous_indice_o3_valeur`.
- The integration reads the level from the value, and falls back on the label.
- On 12/12/2026, Beaucouzé and Angers had the same values as
  `data.airpl.org/api/v1/indice/commune/`, the API behind airpl.org.
- The index changes on **5 January 2027** (new European directive: lower
  thresholds, hourly index). The dataset's format may change then.

## Pollinarium (`pollinarium-sentinelle-angers`)

- 16 species, **no date**: one row per species with its current state only.
  The dataset's `metas.default.modified` (`GET /catalog/datasets/<id>`) tells
  when the data last changed.
- `state` is an integer (0 = no emission) and `value` a French label
  (`"pas d'émission"`); `group` is Arbre, Graminée or Herbacée. In December every
  species is at 0, so the other codes are unknown: any `state` above 0 is taken
  as "emitting", and the label is shown as is.
- Licence: ODbL (not the Licence Ouverte of the other datasets).

## Pollen index (Atmo Data, Atmo France)

- API `https://admindata.atmo-france.org/api`, documented at `/api/doc/v2`:
  free account validated by Atmo France, `POST /api/login` with
  `{"username", "password"}` returns a JWT valid 24 hours, sent as
  `Authorization: Bearer`. Licence ODbL, credit "Source : Atmo France / AASQA".
- `GET /v2/data/indices/pollens?format=geojson&code_zone=<INSEE>&date=…&date_historique=…&with_geom=false`:
  one feature per commune and forecast day (`date_ech`), today to J+2.
  `code_qual` (sometimes a string) 0–6 (0 unavailable, 1 very low … 6 extremely
  high), `code_<taxon>` and `conc_<taxon>` (grains/m³) for `aul`, `boul`,
  `gram`, `arm`, `ambr`, `oliv`; `pollen_resp` lists the responsible taxa by
  latin name; `alerte` is a boolean; `source` is the AASQA.
- **To check with an account**: how `date` and `date_historique` select the
  forecast days. The fixture was taken from the WFS layer below (same fields);
  re-record it with `ATMO_DATA_USERNAME`/`ATMO_DATA_PASSWORD` set.
- The same data is in the open WFS layer `ind_pol:ind_pol` of
  `data.atmo-france.org/geoserver`, without account, but it answers 403 to a
  client that identifies itself (an integration User-Agent), so the
  integration uses the account API.
- Atmo Data also has the ATMO index (last 3 days): a candidate for a later
  version.

## Pollution episodes (Atmo Data)

- `GET /v2/data/episodes/3jours?format=geojson&code_zone=<department>`: one
  feature per pollutant and day, for **yesterday, today and tomorrow**
  (`echeance` -1, 0, 1; not J+2). Checked on 12/12/2026 in the open WFS layer
  `alrt:alrt3j`, same fields: Maine-et-Loire (`code_zone` 49) has PM10, ozone
  and NO₂.
- `etat` is `PAS DE DEPASSEMENT`, `INFORMATION ET RECOMMANDATION`,
  `ALERTE SUR PERSISTANCE` or `ALERTE`. `lib_pol` and `code_pol` differ between
  AASQA (`Ozone` / `OZONE`, code 08 here and 7 elsewhere): the integration reads
  the slugified label. `date_maj` ends with `Z`.

## Irigo public transport (GTFS and GTFS-RT)

Checked on 12/12/2026 on the feeds listed by the dataset
`angers-loire-metropole-horaires-reseau-irigo-gtfs-rt` (5 addresses, read at
start-up with the known values as fallback; SIRI is not used). Recorded by
[`scripts/record_irigo_fixtures.py`](../scripts/record_irigo_fixtures.py),
reduced to lines 8 and C.

- **GTFS** (`chouette.enroute.mobi`, 4.7 MB): answers with `ETag` and
  `Last-Modified`, and `304` to a conditional request. Valid three months
  (`feed_end_date`). 1,771 stop points without parent station
  (`location_type` 0): one `stop_id` per direction (`1RALL`, `2RALL`), hence
  the grouping by `stop_name` (875 names). 104 lines, 3 of them trams
  (`route_type` 0: A, B, C), official colours in `route_color`.
  `calendar.txt` + `calendar_dates.txt` (holidays). Times may go past 24:00.
- **Trip updates** (`ara-api.enroute.mobi`): **absolute** times (`time`),
  without `delay` or `start_date`, up to 5 days ahead for some trips. The delay
  is computed against the scheduled time of the same trip on the same day.
  Only trips with a `vehicle` are really tracked; the others repeat the
  timetable. Stops not served are `SKIPPED` (seen during the tram incident of
  12/12: Ralliement skipped).
- **Alerts** (`notify.ratpdev.com`): protobuf, although the header says
  `application/json`. Targeted by `route_id` (not by stop), French text
  without a language code, link to the detour PDF. Some last for months
  ("Ligne réservée", roadworks detours).
- The three servers accept the `User-Agent` header of the integration.

## Car parks (`parking-angers`, `angers_stationnement`)

- `parking-angers` (ALTER, ODbL): only `nom` and `disponible`, 19 car parks,
  updated every minute (the dataset's `modified` follows). No timestamp per
  record: the integration shows the dataset's `modified` as `updated`. The
  description of the dataset still says it is "temporarily unavailable"
  (12/12/2026) although the data flows.
- `nom` is a technical name ("Saint Laud 2", "Republique"). The description
  says to join on an `id_parking` field of `angers_stationnement` that does
  not exist. The integration matches by name (accents, articles, "St",
  "2"/"II" ignored), plus the alias Republique → 49007-P-003 (Fleur d'Eau
  Les Halles, place de la République).
- `angers_stationnement` (18 car parks, schema etalab/schema-stationnement):
  `nb_places`, `adresse`, `xlong`/`ylat`, `nb_pmr`,
  `nb_voitures_electriques`, `hauteur_max` (centimetres), `tarif_1h`…
  (`0.0` for most at 1 h), `gratuit` as `VRAI`/`FAUX`. No opening hours
  (`horaires` is empty).
- Not matched for sure: Berges De Maine, Chateau, Mitterrand Rennes (no
  description, or two candidates).

## Works (0.7)

- **Dataset** `info-travaux` (City of Angers, ODbL): works and events of the
  Info Travaux service, for the City of Angers only (the other communes do not
  publish theirs). Past works are kept (5,419 rows): the integration asks for
  `endat >= now()` within the radius, with
  `within_distance(geo_point_2d, geom'POINT(lon lat)', <radius>m)`.
- `geo_point_2d` is a point (no row without one on 12/12/2026);
  `startat`/`endat` are UTC times; `traffic` is `normal`, `slow` or
  `deviated` (about 40 rows each for the last two, 3 `normal`); `type` is
  `other` or `event`; `istramway` is 0 or 1 (rarely 1).
- On 12/12/2026: 80 works not over yet, 23 within 1 km of place du
  Ralliement, none within 2 km of the square des Camélias in Beaucouzé
  (hence the option to follow a Home Assistant zone).
- The dataset changes during the day: the integration refreshes every hour.

## Drop-off points and sorting guide (1.0)

- `point-apport-volontaire-dechets` (Angers Loire Métropole, ODbL, updated
  daily): 1,025 sites in 29 communes (614 in Angers). One row per site with
  `adresse`, `nom_commune`, `point_geo_pav` and one code column per stream:
  `verre` (683 sites), `tri` (493), `ordures_menageres` (458) and
  `bio_dechets` (313). A missing stream is the **string** `"<null>"`, not a
  null: the integration filters on `<column> is not null and <column> !=
  "<null>"`. Addresses are in capitals without accents. `order_by=distance(
  point_geo_pav, geom'POINT(lon lat)')` returns the closest first.
- `points-dapport-volontaire-textile` (ODbL): 122 textile bins, `adresse`,
  `nom_com`, `collecteur`, `geo_point_2d`; `date_maj` of the rows is 2023,
  the dataset itself was modified on 9/12/2026.
- `nomenclature-des-dechets` (ODbL): 199 rows, 173 once the repeated ones are
  removed. `produits`, `typologie_des_dechets` (13 categories),
  `qu_est_ce_que_j_en_fais` (free text listing the destinations, separated by
  commas, e.g. `composteur , tri (sac , bac , point d'apport volontaire)`),
  `qu_est_ce_que_j_en_fais_tri_a_proximite` (codes `TAP01` recycling, `TAP02`
  household waste, `TAP03` glass, `TAP04` recycling centre, `TAP07` pharmacy,
  `TAP08` supermarkets, `TAP09` compost, `TAP10` charities, `TAP11` firewood,
  `TAP12` garage, `TAP14` specialist; food waste bins have no code, only the
  text), `que_va_t_il_devenir`, `comment_eviter_de_le_produire`. The
  integration reads the destinations from the text, which is complete.
