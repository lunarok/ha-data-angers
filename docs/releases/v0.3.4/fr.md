Data Angers **0.3.4** : épisodes de pollution et alerte pollen.

### Nouveautés
1. **Épisodes de pollution** : un nouveau module, à cocher dans **Configurer**, ajoute à l'appareil Qualité de l'air les capteurs « Épisode de pollution » et « Épisode de pollution demain ». Ils indiquent si le préfet a déclenché une procédure d'information et recommandation ou d'alerte dans le département, et pour quels polluants. Il utilise le même compte Atmo Data que le module Pollen.
2. **Alerte pollen** : un capteur binaire « Alerte » sur l'appareil Pollen, plus simple à utiliser dans une automatisation que l'attribut de l'indice.
3. Indice pollen : nouvel attribut `source`. Taxons : nouvel attribut `concentration_unit` (grains/m³).

### Changements
- L'attribut `responsible` de l'indice pollen est vide quand l'indice est « très faible ». À ce niveau, Atmo France cite les six pollens, ce qui ne veut rien dire.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
- Un compte Atmo Data gratuit pour les modules Pollen et Épisodes de pollution.
