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

## Qualité de l'air (`dataairplqualiteairangers`)

- Une ligne par commune de la métropole (29) et par jour, depuis février 2024,
  publiée par Air Pays de la Loire. `code_insee_commune` est un **entier**.
- Seuls **aujourd'hui et demain** sont prévus (la description parle de J+2, mais
  le portail s'arrête au lendemain ; l'API d'Air Pays de la Loire,
  `data.airpl.org`, a J+2). La copie du portail est rafraîchie environ une fois
  par jour (7 h 50 UTC le 12/12/2026).
- `indice` est un libellé français en minuscules (`bon`, `moyen`, `dégradé`,
  `mauvais`…), `valeur` va de 1 à 6 et `couleur` est la couleur officielle.
  Depuis 2024, seuls les niveaux 1 à 4 apparaissent. Le champ du libellé de
  l'ozone s'écrit **`sous_indice_03`** (zéro), sa valeur `sous_indice_o3_valeur`.
- L'intégration lit le niveau dans la valeur, et à défaut dans le libellé.
- Le 12/12/2026, Beaucouzé et Angers avaient les mêmes valeurs que
  `data.airpl.org/api/v1/indice/commune/`, l'API derrière airpl.org.
- L'indice change le **5 janvier 2027** (nouvelle directive européenne : seuils
  abaissés, indice horaire). Le format du jeu de données pourra changer à ce moment.

## Pollinarium (`pollinarium-sentinelle-angers`)

- 16 espèces, **sans date** : une ligne par espèce avec son seul état actuel.
  Les métadonnées du jeu (`metas.default.modified`, `GET /catalog/datasets/<id>`)
  donnent la date du dernier changement.
- `state` est un entier (0 = pas d'émission) et `value` un libellé français
  (`"pas d'émission"`) ; `group` vaut Arbre, Graminée ou Herbacée. En décembre,
  toutes les espèces sont à 0 : les autres codes sont inconnus. Tout `state`
  supérieur à 0 est compté « en émission », et le libellé est affiché tel quel.
- Licence : ODbL (et non la Licence Ouverte des autres jeux).

## Indice pollen (Atmo Data, Atmo France)

- API `https://admindata.atmo-france.org/api`, documentée sur `/api/doc/v2` :
  compte gratuit validé par Atmo France, `POST /api/login` avec
  `{"username", "password"}` renvoie un JWT valable 24 heures, envoyé en
  `Authorization: Bearer`. Licence ODbL, mention « Source : Atmo France / AASQA ».
- `GET /v2/data/indices/pollens?format=geojson&code_zone=<INSEE>&date=…&date_historique=…&with_geom=false` :
  une entité par commune et par jour de prévision (`date_ech`), de J à J+2.
  `code_qual` (parfois en texte) de 0 à 6 (0 indisponible, 1 très faible … 6
  extrêmement élevé), `code_<taxon>` et `conc_<taxon>` (grains/m³) pour `aul`,
  `boul`, `gram`, `arm`, `ambr`, `oliv` ; `pollen_resp` liste les taxons
  responsables par nom latin ; `alerte` est un booléen ; `source` est l'AASQA.
- **À vérifier avec un compte** : la façon dont `date` et `date_historique`
  choisissent les jours de prévision. La fixture vient de la couche WFS
  ci-dessous (mêmes champs) ; réenregistrez-la avec `ATMO_DATA_USERNAME` et
  `ATMO_DATA_PASSWORD` définis.
- Les mêmes données sont dans la couche WFS ouverte `ind_pol:ind_pol` de
  `data.atmo-france.org/geoserver`, sans compte, mais elle répond 403 à un
  client qui s'identifie (User-Agent de l'intégration) : l'intégration passe
  donc par l'API à compte.
- Atmo Data fournit aussi l'indice ATMO (3 derniers jours) : piste pour une
  prochaine version.

## Épisodes de pollution (Atmo Data)

- `GET /v2/data/episodes/3jours?format=geojson&code_zone=<département>` : une
  entité par polluant et par jour, pour **hier, aujourd'hui et demain**
  (`echeance` -1, 0, 1 ; pas de J+2). Vérifié le 12/12/2026 dans la couche WFS
  ouverte `alrt:alrt3j`, mêmes champs : le Maine-et-Loire (`code_zone` 49) a
  PM10, ozone et NO₂.
- `etat` vaut `PAS DE DEPASSEMENT`, `INFORMATION ET RECOMMANDATION`,
  `ALERTE SUR PERSISTANCE` ou `ALERTE`. `lib_pol` et `code_pol` varient d'une
  AASQA à l'autre (`Ozone` / `OZONE`, code 08 ici et 7 ailleurs) : l'intégration
  lit le libellé normalisé. `date_maj` se termine par `Z`.

## Pour les modules suivants

- **Travaux** (`info-travaux`) : `location` est une Feature GeoJSON (un Point
  pour l'instant) et `geo_point_2d` un point ; `startat`/`endat` sont en UTC ;
  `traffic` est un code (`slow`, `deviated`…). Les chantiers passés restent
  (5 419 lignes) : filtrer sur `endat`.
