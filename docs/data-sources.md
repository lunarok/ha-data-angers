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

## For later modules

- **Works** (`info-travaux`): `location` is a GeoJSON Feature (a Point so far)
  and `geo_point_2d` a point; `startat`/`endat` are UTC; `traffic` is a code
  (`slow`, `deviated`…). Past works are kept (5,419 rows): filter on `endat`.
