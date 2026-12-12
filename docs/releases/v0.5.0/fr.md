Data Angers **0.5.0** : un seul bouton **Ajouter un équipement** par lieu.

### Nouveautés
- Les cases à cocher des modules disparaissent. Sur la page de l'intégration, **Ajouter un équipement** sur un lieu ouvre un menu : **Déchets**, **Qualité de l'air**, **Pollen** (une fois par lieu) et **Arrêt Irigo** (autant que voulu, sans passer par les options).
- Chaque équipement a ses propres réglages, modifiables avec son bouton ⋮ puis **Reconfigurer** : déchèterie (Déchets), indice et épisodes de pollution (Qualité de l'air), espèces suivies (Pollen), lignes et directions (Arrêt Irigo).
- À la création d'un lieu, ses premiers équipements se choisissent encore en une étape ; les autres s'ajoutent à tout moment.
- Le compte Atmo Data n'est demandé qu'une fois, la première fois qu'un équipement en a besoin (Pollen, ou épisodes de pollution).

### Migration
- Les lieux créés avant la 0.5.0 sont convertis au démarrage de Home Assistant : chaque module coché devient un équipement avec les mêmes réglages, les arrêts Irigo deviennent des équipements du lieu. Les entités gardent leurs identifiants, leurs noms et leur historique ; tableaux de bord et automatisations continuent de marcher.
- Le bouton **Configurer** du lieu disparaît : utilisez **Reconfigurer** sur l'équipement.
- Revenir en 0.4.x après cette mise à jour n'est pas pris en charge (le lieu se chargerait sans ses équipements).

### Prérequis
- Home Assistant **2026.3** ou plus récent.
