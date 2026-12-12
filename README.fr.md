<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers pour Home Assistant

🇬🇧 [Read in English](README.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)

Une intégration Home Assistant qui rassemble les données publiques utiles au quotidien sur **Angers Loire Métropole** (29 communes), à partir du portail [data.angers.fr](https://data.angers.fr).

> **État : en développement.** La 0.3.6 ajoute la carte de tableau de bord Déchets. Les transports Irigo arrivent en 0.4.0.

## Fonctionnalités

| Module | Version | Ce que vous obtenez |
|---|---|---|
| Lieu | 0.1 | Votre adresse, à partir d'une zone Home Assistant, d'une adresse saisie ou d'un point sur la carte. Un lieu hors d'Angers Loire Métropole est refusé. |
| Déchets | 0.2 | Prochaine collecte par catégorie, capteurs « aujourd'hui » et « demain », calendrier des collectes, déchèterie la plus proche (ouverte ou fermée). |
| Qualité de l'air | 0.3 | Indice de qualité de l'air et sous-indices de votre commune, aujourd'hui et demain. |
| Épisodes de pollution | 0.3.4 | Procédures préfectorales d'information et d'alerte de votre département, aujourd'hui et demain (compte Atmo Data gratuit). |
| Pollen | 0.3 | Indice pollen de votre commune et niveau de 6 pollens (compte Atmo Data gratuit), espèces en émission au pollinarium d'Angers. |
| Transports Irigo | 0.4 | Prochains passages à vos arrêts (temps réel), perturbations. |
| Parkings, travaux, ZFE | 0.5 | Places libres, chantiers à proximité, présence dans la ZFE. |
| Cartes Qualité de l'air et Pollen | 0.3.5 | Cartes Lovelace fournies avec l'intégration, une par appareil : qualité de l'air et épisodes de pollution ; pollen et pollinarium. |
| Carte Déchets | 0.3.6 | Prochaine collecte de chaque bac, puis les suivantes, et la déchèterie (ouverte ou fermée, horaires du jour). |
| Autres cartes du tableau de bord | à venir | Une carte pour les autres types d'appareil (Irigo…). |

Déchets, Qualité de l'air et Pollen sont des appareils du même lieu. Les transports Irigo seront un autre type d'appareil, un par arrêt suivi.

## Installation

### Avec HACS (recommandé)

1. Dans HACS, ouvrez le menu ⋮ → **Dépôts personnalisés**.
2. Ajoutez `https://github.com/lunarok/ha-data-angers` avec le type **Intégration**.
3. Cherchez **Data Angers**, installez-la, puis redémarrez Home Assistant.

[![Ouvrir ce dépôt dans HACS sur votre instance Home Assistant.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=lunarok&repository=ha-data-angers&category=integration)

### Manuellement

Copiez `custom_components/data_angers` dans le dossier `custom_components` de votre configuration, puis redémarrez Home Assistant.

Nécessite Home Assistant **2026.3** ou plus récent.

## Configuration

[![Ajouter Data Angers à votre instance Home Assistant.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=data_angers)

**Paramètres → Appareils et services → Ajouter une intégration → Data Angers**, puis :

1. **Choisissez le lieu** :
   - une **zone** Home Assistant (Maison par défaut),
   - une **adresse saisie** (numéro, rue, commune facultative),
   - ou un **point sur la carte**.

   Pour une zone ou un point, l'adresse la plus proche (à moins de 100 m) du référentiel des adresses de la métropole est retenue.
2. **Confirmez** l'adresse trouvée.
3. **Choisissez les modules** à activer. Chaque module crée son propre appareil et ne fait aucune requête s'il est désactivé.

L'adresse est enregistrée une fois pour toutes et n'est jamais recalculée d'elle-même : déplacer la zone ensuite ne change rien. Pour la changer, utilisez **Reconfigurer** sur l'intégration. Les modules se modifient à tout moment avec **Configurer**.

## Module Déchets

L'appareil **Déchets** rassemble :

| Entité | Ce qu'elle indique |
|---|---|
| Prochaine collecte ordures ménagères / Prochaine collecte tri | Date de la prochaine collecte (aujourd'hui compris). Attributs : les 3 prochaines dates, les jours restants, si le jour est décalé par un jour férié, le nom des secteurs. |
| Ordures ménagères aujourd'hui / demain, Tri aujourd'hui / demain | Activé quand il y a une collecte ce jour-là. Ils basculent à minuit. |
| Collectes (calendrier) | Toutes les collectes des 12 prochains mois, en événements sur la journée. |
| Déchèterie ouverte | Si la déchèterie est ouverte maintenant (vérifié chaque minute). Attributs : nom, adresse, téléphone, position et horaires du jour. |
| Déchèterie : prochain changement | Prochaine ouverture si elle est fermée, prochaine fermeture si elle est ouverte. |

- Les secteurs de collecte sont déduits de la rue et du numéro : côtés pair et impair, plages de numéros et semaines de jours fériés sont pris en compte. Une rue desservie seulement par un point d'apport volontaire (PAV) n'a pas d'entité de collecte.
- Les décalages des jours fériés sont déjà dans le calendrier publié par la métropole : les capteurs les suivent sans rien régler.
- La déchèterie est la plus proche par défaut. Choisissez-en une autre dans **Configurer**.
- Les données sont rafraîchies toutes les 6 heures (calendrier) et toutes les 24 heures (horaires des déchèteries).

Exemple, un rappel la veille au soir :

```yaml
triggers:
  - trigger: time
    at: "19:00:00"
conditions:
  - condition: state
    entity_id: binary_sensor.dechets_tri_demain
    state: "on"
actions:
  - action: notify.notify
    data:
      message: "Sortir la poubelle de tri ce soir."
```

## Module Qualité de l'air

L'appareil **Qualité de l'air** rassemble :

| Entité | Ce qu'elle indique |
|---|---|
| Indice / Indice demain | Indice de votre commune, par Air Pays de la Loire : bon, moyen, dégradé, mauvais, très mauvais, extrêmement mauvais (ou événement). Attributs : valeur numérique (1 à 6), couleur officielle, jour, dernière mise à jour. |
| Indice PM2,5, PM10, O₃, NO₂, SO₂ | Sous-indice de chaque polluant aujourd'hui ; l'indice est le plus mauvais d'entre eux. Les mêmes pour demain, désactivés par défaut. |
| Valeur de l'indice | L'indice du jour en nombre (1 à 6), avec des statistiques à long terme pour les graphiques d'historique. Désactivé par défaut. |

- L'indice porte sur la commune de l'adresse ; les capteurs du jour prennent les valeurs du lendemain à minuit. Rafraîchi toutes les heures, sans compte.
- À partir du **5 janvier 2027**, l'indice national change (seuils abaissés, valeurs horaires) : attendez-vous à plus de jours « dégradé », sans que l'air soit pour autant plus pollué.

## Module Épisodes de pollution

Quand la pollution dépasse un seuil, le préfet déclenche une procédure d'**information et recommandation**, ou d'**alerte**, pour le département. Ce module, qui demande un compte Atmo Data gratuit (voir le module Pollen), ajoute à l'appareil **Qualité de l'air** :

| Entité | Ce qu'elle indique |
|---|---|
| Épisode de pollution / Épisode de pollution demain | « Épisode » quand une procédure s'applique, sinon « Aucun épisode ». Attributs : procédure (aucune, information et recommandation, alerte sur persistance, alerte), polluants concernés (o3, pm10, no2…), département, jour, mise à jour. |

- Les procédures sont décidées par département (Maine-et-Loire pour Angers Loire Métropole) par Air Pays de la Loire et la préfecture. Rafraîchi toutes les heures.

## Module Pollen

Le module Pollen demande un **compte Atmo Data**, gratuit : [demande de compte](https://admindata.atmo-france.org/inscription-api) (Atmo France le valide sous quelques jours). L'identifiant (choisi à l'inscription, ce n'est pas l'adresse e-mail) et le mot de passe sont demandés quand vous activez le module ; s'ils ne marchent plus, Home Assistant vous propose de les saisir à nouveau.

L'appareil **Pollen** rassemble :

| Entité | Ce qu'elle indique |
|---|---|
| Indice / Indice demain | Indice pollen de votre commune (Atmo France, calculé par Air Pays de la Loire) : très faible, faible, modéré, élevé, très élevé, extrêmement élevé. Attributs : valeur (1 à 6), pollens responsables (vide à « très faible » : Atmo France cite alors les six), alerte, source, jour, mise à jour. |
| Indice aulne, bouleau, graminées, armoise, ambroisie, olivier | Niveau de chaque pollen aujourd'hui, avec la concentration modélisée et son unité (grains/m³) en attributs. Les mêmes pour demain, désactivés par défaut. |
| Indice après-demain | Le même indice à deux jours. Désactivé par défaut. |
| Valeur de l'indice | L'indice du jour en nombre (1 à 6), avec des statistiques à long terme. Désactivé par défaut. |
| Concentration aulne, bouleau, graminées, armoise, ambroisie, olivier | Concentration modélisée du jour en grains/m³, avec des statistiques à long terme pour suivre une saison pollinique. |
| Alerte | « Alerte » quand Atmo France déclenche une alerte pollen aujourd'hui pour votre commune. |
| Espèces en émission | Nombre d'espèces qui émettent du pollen en ce moment au pollinarium sentinelle d'Angers (parc de Bellefontaine). Attributs : leurs noms, leurs groupes et la dernière mise à jour du pollinarium. |
| *Espèce* en émission | « En émission » quand l'espèce émet du pollen, sinon « Pas d'émission ». Seulement pour les espèces cochées dans **Configurer** (16 espèces : aulne, noisetier, bouleau, chêne, cyprès, frêne, saule, graminées, plantain, armoise…). |

- Les deux sources se complètent : l'**indice** est une prévision modélisée par commune (aujourd'hui, demain) ; le **pollinarium** dit quelles espèces les jardiniers voient émettre maintenant à Angers, souvent avant que l'indice ne monte.
- Rafraîchi toutes les heures (indice) et toutes les 3 heures (pollinarium).

Exemple, une notification quand le bouleau commence à émettre. Les identifiants d'entités suivent la langue de Home Assistant au moment de leur création : en anglais, c'est `binary_sensor.pollen_bouleau_emitting`. Vérifiez le vôtre dans **Paramètres → Appareils et services → Entités**.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.pollen_bouleau_en_emission
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Début des pollens de bouleau à Angers."
```

## Cartes du tableau de bord

L'intégration fournit une carte par type d'appareil, chargée automatiquement (rien à ajouter dans **Ressources**). Dans un tableau de bord : **Ajouter une carte**, cherchez **Data Angers**, puis choisissez le lieu. Chaque carte trouve seule les capteurs de son appareil ; son titre est le nom de l'appareil, sauf si vous en saisissez un.

- **Data Angers — Waste** : prochaine collecte de chaque bac (aujourd'hui, demain, le jour de la semaine ou dans combien de jours), les dates suivantes, une étiquette quand une collecte est décalée, et la déchèterie : ouverte ou fermée, prochaine ouverture ou fermeture, horaires du jour.
- **Data Angers — Air quality** : indice aujourd'hui et demain dans sa couleur officielle, chaque polluant sur une barre à 6 niveaux, et un bandeau quand un épisode de pollution (information ou alerte) est annoncé.
- **Data Angers — Pollen** : indice aujourd'hui et demain, chaque pollen sur une barre à 6 niveaux avec sa concentration, l'alerte pollen et les espèces en émission au pollinarium d'Angers.

```yaml
type: custom:data-angers-air-card   # ou data-angers-pollen-card, data-angers-waste-card
entry: <le lieu, choisi dans l'éditeur visuel>
show_tomorrow: true                 # cartes Qualité de l'air et Pollen
show_pollinarium: true              # carte Pollen seulement
show_recycling_centre: true         # carte Déchets seulement
```

Après une mise à jour, rechargez la page (Ctrl+F5) si une carte ne change pas.

## Données et licences

- Données : Angers Loire Métropole et Ville d'Angers, publiées sur [data.angers.fr](https://data.angers.fr) sous [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Qualité de l'air : Air Pays de la Loire. Indice pollen : « Source : Atmo France / AASQA » (Air Pays de la Loire), via Atmo Data, sous [ODbL](https://opendatacommons.org/licenses/odbl/). Pollinarium sentinelle d'Angers : Air Pays de la Loire, sous ODbL.
- Cette intégration n'est **pas** un produit officiel d'Angers Loire Métropole.
- Code : [GPL-3.0](LICENSE). Icône et logo : création originale du projet, sous la même licence (sources dans [`docs/brand`](docs/brand)).

## Dépannage

- **« Aucune adresse d'Angers Loire Métropole à moins de 100 m »** : le point est hors des 29 communes, ou dans un secteur sans adresse proche. Saisissez plutôt l'adresse.
- **Pas d'entité de collecte, ou une date inattendue** : les diagnostics listent les secteurs trouvés pour l'adresse. Comparez-les avec le calendrier sur le site d'Angers Loire Métropole et ouvrez un ticket.
- Téléchargez les **diagnostics** depuis la page de l'intégration pour ouvrir un ticket. Adresses et coordonnées y sont masquées.

## Développement

```bash
python3.14 -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt ruff
pytest
ruff check . && ruff format --check .
```

Les tests tournent sans réseau, sur des réponses enregistrées du portail.

### Publier une version

1. Chaque pull request qui modifie l'intégration vise la prochaine version : elle incrémente `version` dans `manifest.json` si la version actuelle est déjà publiée, et ajoute ses lignes à `docs/releases/vX.Y.Z/en.md` et `fr.md`. Un contrôle sur la pull request vérifie les deux.
2. Pour publier : **Actions → Release → Run workflow** sur `main`, sans rien saisir. Le workflow lit la version dans `manifest.json`, lance la validation complète, crée le tag `vX.Y.Z` et publie la release avec les notes et `data_angers.zip`, que HACS installe. Une version avec suffixe (`0.2.0-beta.1`) est publiée en pré-version ; cochez *draft* pour relire les notes avant publication.
