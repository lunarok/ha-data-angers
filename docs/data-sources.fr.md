# Sources de données : ce que renvoie vraiment le portail

*English: [data-sources.md](data-sources.md)*

Vérifié sur data.angers.fr (Opendatasoft Explore v2.1) le 12 décembre 2026. Les
réponses sont enregistrées dans [`tests/fixtures`](../tests/fixtures) par
[`scripts/record_fixtures.py`](../scripts/record_fixtures.py) ; les tests ne
répondent qu'aux requêtes exactes enregistrées.

## Référentiel d'adresses (`ref_loc_adresse`)

- `numero_adresse`, `code_insee_commune` et `id_voie_sig` sont des **entiers** ;
  `id_voie_fantoir` est un texte de 4 caractères (`"0005"`). L'intégration les
  enregistre tous en texte.
- Le numéro peut avoir un suffixe dans `suffixe_adresse` (`BIS`, `A`…) : 6 923
  adresses en ont un.
- `search()` ignore les accents et la casse, et trouve aussi des morceaux de
  mots : `rue du mail` trouve *Rue du Grand Maillet* et *Rue Maillé*.
- Les noms sont en majuscules sans accents (`SQUARE DES CAMELIAS`, `BEAUCOUZE`) ;
  les versions accentuées sont dans `nom_complet_voie_accentue` et `nom_commune_accentue`.

## Secteurs de collecte (`secteurs-de-collecte-tri-et-plus`)

- **`id_voie` est l'`id_voie_sig` du référentiel**, en texte (`"2323"` ↔
  `2323`). Pas le code FANTOIR. Il est propre à une commune.
- 1 405 lignes sur 21 347 n'ont pas d'`id_voie` (surtout hors Angers) : on les
  retrouve par `typvoie + " " + libvoie` = `nom_complet_voie`, dans la commune
  (`codinsee`).
- Catégories (`cat_secteur`) : `OM` (ordures ménagères), `TRI` et `PAV` (point
  d'apport volontaire : pas de collecte en porte-à-porte).
- `icote` : `T` les deux côtés, `P` numéros pairs, `I` numéros impairs, et deux
  fois vide (traité comme `T`). `num_debut`/`num_fin` sont du texte, `0`–`9999`
  pour toute la rue. Une rue peut être découpée, avec des trous couverts par une
  autre catégorie : rue Marcel Pajotin, OM/TRI pour les impairs, les pairs 0–14
  et 22 et plus, et PAV pour 16–20.
- Une rue peut avoir **deux secteurs dans une catégorie** : certaines rues
  d'Angers ont un secteur `OM EXCEPTION` pour les semaines de jours fériés. Les
  dates sont donc fusionnées par catégorie, pas prises dans un seul secteur.

## Calendrier de collecte (`calendrier-tri-et-plus`)

- Seulement les dates à venir, d'aujourd'hui à la fin de l'année suivante (5 006 lignes).
- `date_collecte` est une date (`"2026-12-17"`) ; la comparer avec `date'AAAA-MM-JJ'`.
- `exception = "O"` marque un décalage de jour férié. Il **remplace** le jour
  habituel (le jeudi est absent quand le vendredi est marqué) : chaque date est
  gardée telle quelle.
- Les exceptions utilisent soit l'identifiant du secteur habituel (Beaucouzé),
  soit le secteur `OM EXCEPTION` séparé ci-dessus (Angers).
- Un secteur PAV peut avoir une date isolée (le 1er janvier), qui ne semble pas être une vraie collecte : PAV n'est pas affiché comme une collecte.

## Déchèteries (`decheterie-angers-loire-metropole`, `decheterie_horaires`)

- 10 déchèteries ; `id_decheterie`, `nom_decheterie`, `point_geo`.
- Le jeu des horaires a **une ligne par jour et par créneau** (`jour` est une
  date), de janvier 2026 à septembre 2027. Un jour sans ligne est fermé ;
  `ouvert_on = "N"` marque une fermeture (181 lignes). Les heures sont locales.
- Les deux jeux sont reliés par le nom (`nom_equipement` = `nom_decheterie`).

## Pour les modules suivants

- **Pollinarium** : 16 espèces ; `state` est un entier (0 = pas d'émission) et
  `value` un libellé français (`"pas d'émission"`) ; `group` vaut Arbre, Graminée ou Herbacée.
- **Travaux** (`info-travaux`) : `location` est une Feature GeoJSON (un Point
  pour l'instant) et `geo_point_2d` un point ; `startat`/`endat` sont en UTC ;
  `traffic` est un code (`slow`, `deviated`…). Les chantiers passés restent
  (5 419 lignes) : filtrer sur `endat`.
