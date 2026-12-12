<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers pour Home Assistant

🇬🇧 [Read in English](README.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)
[![Tests](https://github.com/lunarok/ha-data-angers/actions/workflows/tests.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/tests.yml)

Une intégration Home Assistant qui rassemble les données publiques utiles au quotidien sur **Angers Loire Métropole** (29 communes), à partir du portail [data.angers.fr](https://data.angers.fr).

> **État : en développement.** La 0.1.0 ne contient que la configuration du lieu. Le module Déchets arrive en 0.2.0.

## Fonctionnalités

| Module | Version | Ce que vous obtenez |
|---|---|---|
| Lieu | 0.1 | Votre adresse, à partir d'une zone Home Assistant, d'une adresse saisie ou d'un point sur la carte. Un lieu hors d'Angers Loire Métropole est refusé. |
| Déchets | 0.2 | Prochaine collecte par catégorie, capteurs « aujourd'hui » et « demain », calendrier des collectes, déchèterie la plus proche (ouverte ou fermée). |
| Air et pollens | 0.3 | Indice de qualité de l'air et sous-indices (jour et lendemain), espèces de pollen en émission à Angers. |
| Transports Irigo | 0.4 | Prochains passages à vos arrêts (temps réel), perturbations. |
| Parkings, travaux, ZFE | 0.5 | Places libres, chantiers à proximité, présence dans la ZFE. |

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

## Données et licences

- Données : Angers Loire Métropole et Ville d'Angers, publiées sur [data.angers.fr](https://data.angers.fr) sous [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Qualité de l'air : Air Pays de la Loire. Pollens : pollinarium sentinelle d'Angers.
- Cette intégration n'est **pas** un produit officiel d'Angers Loire Métropole.
- Code : [GPL-3.0](LICENSE). Icône et logo : création originale du projet, sous la même licence (sources dans [`docs/brand`](docs/brand)).

## Dépannage

- **« Aucune adresse d'Angers Loire Métropole à moins de 100 m »** : le point est hors des 29 communes, ou dans un secteur sans adresse proche. Saisissez plutôt l'adresse.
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
