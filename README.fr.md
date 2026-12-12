<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers pour Home Assistant

🇬🇧 [Read in English](README.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)

Une intégration Home Assistant qui rassemble les données publiques utiles au quotidien sur **Angers Loire Métropole** (29 communes), à partir du portail [data.angers.fr](https://data.angers.fr).

**État : stable (1.0).** Déchets, points d'apport et « Où jeter ? », qualité de l'air, épisodes de pollution, pollen, arrêts Irigo, parkings et travaux, chacun avec sa carte, en français et en anglais. Les [notes de version](https://github.com/lunarok/ha-data-angers/releases) détaillent les changements depuis la 0.1.


## Fonctionnalités

| Module | Version | Ce que vous obtenez |
|---|---|---|
| Lieu | 0.1 | Votre adresse, à partir d'une zone Home Assistant, d'une adresse saisie ou d'un point sur la carte. Un lieu hors d'Angers Loire Métropole est refusé. |
| Déchets | 0.2 | Prochaine collecte par catégorie, capteurs « aujourd'hui » et « demain », calendrier des collectes, déchèterie la plus proche (ouverte ou fermée). |
| Points d'apport | 1.0 | Bornes à verre, de tri, à ordures ménagères, à biodéchets et textile les plus proches, avec leur distance. |
| Où jeter ? | 1.0 | Une action qui cherche dans le guide du tri de la métropole (où va un déchet, ce qu'il devient), avec la borne la plus proche ; une recherche dans la carte Points d'apport. |
| Qualité de l'air | 0.3 | Indice de qualité de l'air et sous-indices de votre commune, aujourd'hui et demain. |
| Épisodes de pollution | 0.3.4 | Procédures préfectorales d'information et d'alerte de votre département, aujourd'hui et demain (compte Atmo Data gratuit). |
| Pollen | 0.3 | Indice pollen de votre commune et niveau de 6 pollens (compte Atmo Data gratuit), espèces en émission au pollinarium d'Angers. |
| Transports Irigo | 0.4 | Prochains passages à vos arrêts (temps réel), perturbations sur vos lignes. |
| Bouton Ajouter un équipement | 0.5 | Un bouton par lieu pour ajouter déchets, qualité de l'air, pollen ou autant d'arrêts Irigo que voulu ; chaque équipement a ses propres réglages. |
| Parkings | 0.6 | Places libres en temps réel, taux d'occupation et « complet » pour les parkings choisis, avec leur carte. |
| Travaux | 0.7 | Chantiers et événements de la Ville d'Angers près du lieu ou d'une zone (travail, école…) : en cours, à venir, gêne pour la circulation, un calendrier et un événement pour chaque nouveau chantier, avec leur carte. |
| Cartes Qualité de l'air et Pollen | 0.3.5 | Cartes Lovelace fournies avec l'intégration, une par appareil : qualité de l'air et épisodes de pollution ; pollen et pollinarium. |
| Carte Déchets | 0.3.6 | Prochaine collecte de chaque bac, puis les suivantes, et la déchèterie (ouverte ou fermée, horaires du jour). |
| Carte Irigo | 0.5.1 | Prochains passages d'un arrêt par ligne, aux couleurs du réseau, temps réel et perturbations. |
| Assist | 1.1 | Réponses dans Assist : où jeter un déchet, prochaines collectes, passages, parkings, travaux, air et pollen ; outils pour les agents LLM, phrases pour l'agent intégré. |
| Carte Points d'apport | 1.0 | Borne la plus proche de chaque type et recherche « Où jeter ? ». |

Déchets, Points d'apport, Qualité de l'air et Pollen sont des appareils du même lieu. Arrêts Irigo, parkings et travaux sont d'autres types d'appareils, autant que voulu.

## Installation

### Avec HACS (recommandé)

1. Dans HACS, ouvrez le menu ⋮ → **Dépôts personnalisés**.
2. Ajoutez `https://github.com/lunarok/ha-data-angers` avec le type **Intégration**.
3. Cherchez **Data Angers**, installez-la, puis redémarrez Home Assistant.

[![Ouvrir ce dépôt dans HACS sur votre instance Home Assistant.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=lunarok&repository=ha-data-angers&category=integration)

### Manuellement

Copiez `custom_components/data_angers` dans le dossier `custom_components` de votre configuration, puis redémarrez Home Assistant.

Nécessite Home Assistant **2026.10** ou plus récent.

## Configuration

[![Ajouter Data Angers à votre instance Home Assistant.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=data_angers)

**Paramètres → Appareils et services → Ajouter une intégration → Data Angers**, puis :

1. **Choisissez le lieu** :
   - une **zone** Home Assistant (Maison par défaut),
   - une **adresse saisie** (numéro, rue, commune facultative),
   - ou un **point sur la carte**.

   Pour une zone ou un point, l'adresse la plus proche (à moins de 100 m) du référentiel des adresses de la métropole est retenue.
2. **Confirmez** l'adresse trouvée.
3. **Choisissez les premiers équipements** du lieu (déchets, points d'apport, qualité de l'air, épisodes de pollution, pollen). Un équipement absent ne fait aucune requête.

L'adresse est enregistrée une fois pour toutes et n'est jamais recalculée d'elle-même : déplacer la zone ensuite ne change rien. Pour la changer, utilisez **Reconfigurer** sur l'intégration.

### Équipements d'un lieu

Sur la page de l'intégration, le bouton **Ajouter un équipement** du lieu ouvre un menu : **Déchets**, **Points d'apport**, **Qualité de l'air**, **Pollen** (une fois par lieu), **Arrêt Irigo**, **Parking** et **Travaux** (autant que voulu). Les réglages d'un équipement (déchèterie, épisodes de pollution, espèces de pollen, lignes d'un arrêt, zone et rayon des travaux) se changent avec son bouton ⋮, puis **Reconfigurer**. Supprimer un équipement retire ses entités.

Les lieux créés avant la 0.5.0 sont convertis au démarrage de Home Assistant : chaque module coché devient un équipement avec les mêmes réglages, et les entités gardent leurs identifiants et leur historique.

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
- La déchèterie est la plus proche par défaut. Choisissez-en une autre avec **Reconfigurer** sur l'équipement Déchets.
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

## Points d'apport et « Où jeter ? »

L'appareil **Points d'apport** (une fois par lieu, rien à régler) donne les bornes les plus proches, d'après les données d'Angers Loire Métropole :

| Entité | Ce qu'elle indique |
|---|---|
| Borne à verre la plus proche, Borne de tri la plus proche, Borne à ordures ménagères la plus proche, Borne à biodéchets la plus proche, Borne textile la plus proche | Distance jusqu'à la borne la plus proche de ce type, en mètres, à vol d'oiseau. Attributs : adresse, commune, position, et les 5 bornes les plus proches (adresse, commune, distance, position), pour les afficher sur une carte. |

- 1 025 sites pour le verre, le tri, les ordures ménagères et les biodéchets (mis à jour chaque jour par la métropole), et 122 bornes textile. Rafraîchissement une fois par jour.
- Les adresses sont publiées en majuscules sans accents (« RUE DU PRIEURE ») : elles s'affichent « Rue du Prieure ».

**Action `data_angers.where_to_dispose`** (« Où jeter un déchet ? ») : elle cherche dans le guide du tri de la métropole (173 types de déchets) et renvoie, pour chaque déchet trouvé, où il va, ce qu'il devient et comment l'éviter. Ni les accents ni les pluriels ne comptent (« bouteilles », « oeuf », « carton pizza »). Avec un lieu (`config_entry_id`), chaque réponse ajoute la borne la plus proche où le déposer et, s'il va en déchèterie, celle de l'appareil Déchets.

```yaml
action: data_angers.where_to_dispose
data:
  query: bouteille en verre
  config_entry_id: <le lieu>
response_variable: reponse
```

Réponse : `items`, chacun avec `product`, `category`, `destination` (texte du guide), `destinations` (clés : `recycling`, `glass`, `biowaste`, `compost`, `household`, `recycling_centre`, `shops`, `associations`, `pharmacy`, `optician`, `firewood`, `garage`, `specialist`, `textile`), `future`, `tip`, `nearest` (type, adresse, commune, distance, position) et `recycling_centre`. Le guide est relu une fois par jour.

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

Le module Pollen demande un **compte Atmo Data**, gratuit : [demande de compte](https://admindata.atmo-france.org/inscription-api) (Atmo France le valide sous quelques jours). L'identifiant (choisi à l'inscription, ce n'est pas l'adresse e-mail) et le mot de passe sont demandés quand vous ajoutez l'équipement Pollen, ou cochez les épisodes de pollution ; s'ils ne marchent plus, Home Assistant vous propose de les saisir à nouveau.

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
| *Espèce* en émission | « En émission » quand l'espèce émet du pollen, sinon « Pas d'émission ». Seulement pour les espèces cochées avec **Reconfigurer** sur l'équipement Pollen (16 espèces : aulne, noisetier, bouleau, chêne, cyprès, frêne, saule, graminées, plantain, armoise…). |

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

## Module Transports Irigo

Le module Transports Irigo suit les arrêts de votre choix. Chaque arrêt est un **appareil à part** (« Irigo Ralliement ») du lieu : vous pouvez en suivre autant que vous voulez, près de l'adresse ou non.

1. Sur la page de l'intégration, cliquez sur **Ajouter un équipement** du lieu, puis **Arrêt Irigo (bus, tram)**.
2. Tapez une partie du nom de l'arrêt, ou laissez vide pour voir les 15 arrêts les plus proches de l'adresse, avec leurs lignes et la distance.
3. Cochez les lignes et directions à suivre. Si tout est coché, les nouvelles lignes qui desserviront l'arrêt seront suivies aussi.

Les lignes suivies se changent avec le bouton ⋮ de l'arrêt, puis **Reconfigurer**.

Chaque appareil d'arrêt rassemble :

| Entité | Ce qu'elle indique |
|---|---|
| Prochain départ | Heure du prochain départ, toutes lignes suivies confondues. Attributs : ligne, destination, heure théorique, retard (min), temps réel, et les 10 prochains départs. |
| Ligne *8 → Beaucouzé Haute Roche* | Une par ligne et direction : heure du prochain départ. Attributs : retard, temps réel, les 3 prochains départs, nom et couleurs officielles de la ligne. |
| Perturbation | « Problème » quand Irigo annonce une perturbation en cours sur une ligne suivie (déviation, service modifié…). Attributs : titre, texte, lien vers le plan de déviation, lignes, début et fin de chaque perturbation en cours, puis celles des 7 prochains jours. |

- **Horaires** : les horaires théoriques (GTFS) sont téléchargés une fois (environ 5 Mo), gardés dans `.storage/data_angers/` et vérifiés une fois par jour : ils ne sont téléchargés à nouveau que s'ils ont changé. Seuls les horaires des arrêts suivis sont gardés en mémoire.
- **Temps réel** : toutes les 60 secondes, et seulement si au moins un arrêt est suivi. Un passage est marqué « temps réel » quand le bus ou le tram est en ligne ou que son heure a changé ; sinon c'est l'heure théorique. Les arrêts non desservis (déviation, incident) disparaissent des prochains départs.
- Si le flux temps réel tombe, les capteurs continuent avec les horaires théoriques (attribut `realtime_feed` à faux).
- Si un arrêt disparaît des horaires (nouveau réseau), Home Assistant le signale dans **Réparations** : supprimez-le et ajoutez celui qui le remplace.

Exemple, une notification à 7 h 30 si le bus a plus de 5 minutes de retard :

```yaml
triggers:
  - trigger: time
    at: "07:30:00"
conditions:
  - condition: template
    value_template: "{{ state_attr('sensor.irigo_rouairie_ligne_8_les_ponts_de_ce_moulin_marcille', 'delay') | int(0) > 5 }}"
actions:
  - action: notify.notify
    data:
      message: >
        Ligne 8 : {{ state_attr('sensor.irigo_rouairie_ligne_8_les_ponts_de_ce_moulin_marcille', 'delay') }} min de retard.
```

## Parkings

Chaque parking suivi est un **appareil à part** du lieu (« Parking du Ralliement »), avec ses places libres en temps réel. Les 19 parkings gérés par ALTER à Angers sont disponibles.

1. Sur la page de l'intégration, cliquez sur **Ajouter un équipement** du lieu, puis **Parking (places libres en temps réel)**.
2. Choisissez le parking : la liste commence par les plus proches de l'adresse, avec leur capacité et leur distance.

| Entité | Ce qu'elle indique |
|---|---|
| Places libres | Nombre de places libres. Attributs : capacité, adresse, position, places PMR et avec recharge, hauteur maximale (m), tarifs (1 h, 2 h, 24 h, en €, tels que publiés), lien, heure des dernières données. |
| Taux d'occupation | Part des places occupées (%). Seulement pour les parkings dont la capacité est publiée. |
| Complet | « Complet » quand aucune place n'est libre. |

- **Rafraîchissement** : toutes les 5 minutes (le portail met les données à jour chaque minute).
- **Noms** : les données en temps réel utilisent des noms techniques (« Saint Laud 2 »). Ils sont rapprochés de la description du parking (« Parking St Laud II ») par le nom. Trois parkings n'ont pas de description qui corresponde à coup sûr (Berges de Maine, Château, Mitterrand Rennes) : ils affichent leurs places libres, sans capacité ni taux d'occupation.
- Si un parking disparaît des données en temps réel, ses capteurs deviennent indisponibles.

Exemple, une notification quand le parking est presque plein :

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.parking_du_ralliement_places_libres
    below: 20
actions:
  - action: notify.notify
    data:
      message: "Ralliement : plus que {{ states('sensor.parking_du_ralliement_places_libres') }} places."
```

## Travaux

Un appareil **Travaux** suit les chantiers et événements annoncés par la Ville d'Angers ([Info Travaux](https://data.angers.fr/explore/dataset/info-travaux/)) dans un rayon autour du lieu, ou d'une **zone** Home Assistant (travail, école, un proche…). Un même lieu peut suivre plusieurs zones.

1. Sur la page de l'intégration, cliquez sur **Ajouter un équipement** du lieu, puis **Travaux à proximité**.
2. Laissez **Zone** vide pour suivre le lieu, ou choisissez une zone. Réglez le **Rayon** (1 000 m par défaut, de 100 m à 10 km).

| Entité | Ce qu'elle indique |
|---|---|
| Chantiers en cours | Nombre de chantiers en cours dans le rayon. Attributs : la liste des chantiers (titre, description, adresse, début, fin, gêne pour la circulation `normal`/`slow`/`deviated`, tramway, événement, distance en m, position), du plus proche au plus loin, le rayon et le point suivi. |
| Chantiers à venir (7 jours) | Chantiers qui commencent dans les 7 jours, du plus proche dans le temps au plus lointain, mêmes attributs. |
| Circulation perturbée | Allumé quand un chantier en cours ralentit ou dévie la circulation. Attribut `traffic` : la gêne la plus forte. |
| Calendrier | Chaque chantier de son début à sa fin, avec son adresse et sa description. |

- **Seule la Ville d'Angers** publie ses chantiers : autour de Beaucouzé, Avrillé ou Trélazé, seuls les chantiers situés dans Angers et dans le rayon sont trouvés. Choisissez une zone ou un rayon plus grand si le lieu est hors d'Angers.
- **Rafraîchissement** : toutes les heures. Si la zone est supprimée, les entités deviennent indisponibles.
- **Événement** `data_angers_new_works`, déclenché pour chaque chantier qui apparaît dans le rayon (pas pour ceux déjà connus au démarrage). Données : `device`, `config_entry_id`, `id`, `title`, `description`, `address`, `start`, `end`, `traffic`, `tramway`, `event`, `distance`, `latitude`, `longitude`.

Exemple, une notification pour chaque nouveau chantier qui dévie la circulation :

```yaml
triggers:
  - trigger: event
    event_type: data_angers_new_works
    event_data:
      traffic: deviated
actions:
  - action: notify.notify
    data:
      message: >-
        Nouveau chantier ({{ trigger.event.data.device }}) : {{ trigger.event.data.title }},
        à {{ trigger.event.data.distance }} m, à partir du
        {{ as_timestamp(trigger.event.data.start) | timestamp_custom('%d/%m %H:%M') }}.
```

## Assist (voix et discussion)

Data Angers répond aux questions dans Assist, en français et en anglais. Six intentions lisent les appareils de vos lieux :

| Question (exemples) | Réponse |
|---|---|
| « Où jeter une pile ? » | Où va le déchet (guide du tri), la borne la plus proche, la déchèterie et un conseil. |
| « Quand passent les poubelles ? » | Prochaine collecte de chaque bac (ou du bac nommé). |
| « Prochain tram à Ralliement » | 3 prochains passages aux arrêts suivis (ou à l'arrêt nommé). |
| « Combien de places au parking Mail ? » | Places libres des parkings suivis (ou du parking nommé). |
| « Y a-t-il des travaux près de chez moi ? » | Chantiers en cours et dans les 7 jours, circulation perturbée. |
| « Quelle est la qualité de l'air ? » | Qualité de l'air aujourd'hui et demain, pollen, alertes. |

- **Avec un agent LLM** (OpenAI, Anthropic, Google, Ollama…) qui utilise l'API **Assist** : rien à faire. Chaque intention est un outil (`data_angers__where_to_dispose`, `data_angers__next_collection`, `data_angers__next_departure`, `data_angers__parking`, `data_angers__works`, `data_angers__air_pollen`) que l'agent appelle quand il en a besoin.
- **Avec l'agent intégré de Home Assistant** (sans LLM) : une intégration ne peut pas lui ajouter de phrases. Copiez [`docs/assist/custom_sentences/fr/data_angers.yaml`](docs/assist/custom_sentences/fr/data_angers.yaml) (et [`en`](docs/assist/custom_sentences/en/data_angers.yaml)) dans `config/custom_sentences/fr/` (`en/`), puis redémarrez Home Assistant. Adaptez les phrases à votre goût.
- **Entités** : Home Assistant n'expose par défaut à Assist que quelques types de capteurs (température, humidité, PM…). Les intentions ci-dessus n'en ont pas besoin. Pour qu'Assist lise aussi les entités elles-mêmes, exposez-les dans **Paramètres → Assistants vocaux → Exposer** ; les plus utiles sont les prochaines collectes, « Ordures ménagères demain », le prochain départ de chaque arrêt, les places libres de chaque parking et « Circulation perturbée ». Leur nom comprend celui de l'appareil (« Déchets Prochaine collecte tri »), ce qui les garde clairs.

## Cartes du tableau de bord

L'intégration fournit une carte par type d'appareil, chargée automatiquement (rien à ajouter dans **Ressources**). Dans un tableau de bord : **Ajouter une carte**, cherchez **Data Angers**, puis choisissez le lieu. Chaque carte trouve seule les capteurs de son appareil ; son titre est le nom de l'appareil, sauf si vous en saisissez un.

- **Data Angers — Waste** : prochaine collecte de chaque bac (aujourd'hui, demain, le jour de la semaine ou dans combien de jours), les dates suivantes, une étiquette quand une collecte est décalée, et la déchèterie : ouverte ou fermée, prochaine ouverture ou fermeture, horaires du jour.
- **Data Angers — Air quality** : indice aujourd'hui et demain dans sa couleur officielle, chaque polluant sur une barre à 6 niveaux, et un bandeau quand un épisode de pollution (information ou alerte) est annoncé.
- **Data Angers — Pollen** : indice aujourd'hui et demain, chaque pollen sur une barre à 6 niveaux avec sa concentration, l'alerte pollen et les espèces en émission au pollinarium d'Angers.
- **Data Angers — Car parks** (on choisit un ou plusieurs parkings) : places libres en grand, colorées selon l'occupation (vert, orange dès 70 %, rouge dès 90 % ou si complet), avec une barre du taux d'occupation et la capacité.
- **Data Angers — Drop-off points** : la borne la plus proche de chaque type avec son adresse et sa distance, et une recherche **Où jeter ?** qui appelle l'action ci-dessus et affiche où va chaque déchet et la borne la plus proche.
- **Data Angers — Roadworks** (on choisit l'appareil Travaux) : les chantiers en cours, du plus proche au plus loin, avec une icône et une couleur selon la gêne pour la circulation (gris normale, orange ralentie, rouge interdite ou déviée), leur adresse, leur date de fin et leur distance, une étiquette pour le tramway et les événements ; puis les chantiers des 7 prochains jours.
- **Data Angers — Irigo stop** (on choisit l'arrêt plutôt que le lieu) : une ligne par ligne et direction aux couleurs du réseau, avec ses 3 prochains passages (« 3 min » dans l'heure, sinon l'heure), le retard ou l'avance et un repère temps réel ; ou, en décochant **Regrouper par ligne et direction**, les prochains passages de toutes les lignes dans l'ordre. Un bandeau affiche chaque perturbation en cours (lignes, fin, lien vers le plan de déviation).

```yaml
type: custom:data-angers-air-card   # ou data-angers-pollen-card, data-angers-waste-card
entry: <le lieu, choisi dans l'éditeur visuel>
show_tomorrow: true                 # cartes Qualité de l'air et Pollen
show_pollinarium: true              # carte Pollen seulement
show_recycling_centre: true         # carte Déchets seulement
```

```yaml
type: custom:data-angers-irigo-card
device: <l'arrêt, choisi dans l'éditeur visuel>
by_line: true          # false : toutes les lignes ensemble, dans l'ordre
count: 6               # passages affichés (3 au plus par ligne)
show_disruption: true
```

```yaml
type: custom:data-angers-parking-card
devices:               # les parkings, choisis dans l'éditeur visuel
  - <appareil>
show_capacity: true    # barre d'occupation et capacité
```

```yaml
type: custom:data-angers-dropoff-card
entry: <le lieu, choisi dans l'éditeur visuel>
show_search: true      # la recherche « Où jeter ? »
```

```yaml
type: custom:data-angers-works-card
device: <l'appareil Travaux, choisi dans l'éditeur visuel>
show_upcoming: true    # chantiers des 7 prochains jours
limit: 5               # chantiers affichés par liste
```

Après une mise à jour, rechargez la page (Ctrl+F5) si une carte ne change pas.

## Données et licences

- Données : Angers Loire Métropole et Ville d'Angers, publiées sur [data.angers.fr](https://data.angers.fr) sous [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Qualité de l'air : Air Pays de la Loire. Indice pollen : « Source : Atmo France / AASQA » (Air Pays de la Loire), via Atmo Data, sous [ODbL](https://opendatacommons.org/licenses/odbl/). Pollinarium sentinelle d'Angers : Air Pays de la Loire, sous ODbL. Horaires et temps réel Irigo : Angers Loire Métropole / Irigo (RATP Dev), via le jeu `angers-loire-metropole-horaires-reseau-irigo-gtfs-rt`. Parkings : places libres par ALTER (`parking-angers`, sous ODbL), descriptions par la Ville d'Angers (`angers_stationnement`). Travaux : Ville d'Angers, Info Travaux (`info-travaux`, sous ODbL). Points d'apport et guide du tri : Angers Loire Métropole (`point-apport-volontaire-dechets`, `points-dapport-volontaire-textile`, `nomenclature-des-dechets`, sous ODbL).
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
2. Fusionner une telle pull request dans `main` publie la release toute seule (la version de `manifest.json` n'a pas encore de tag). Pour publier à la main, par exemple en *draft* : **Actions → Release → Run workflow** sur `main`, sans rien saisir. Le workflow lit la version dans `manifest.json`, lance la validation complète, crée le tag `vX.Y.Z` et publie la release avec les notes et `data_angers.zip`, que HACS installe. Une version avec suffixe (`0.2.0-beta.1`) est publiée en pré-version ; cochez *draft* pour relire les notes avant publication.
