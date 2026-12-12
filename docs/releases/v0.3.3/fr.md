Data Angers **0.3.3** : correctifs des modules Qualité de l'air et Pollen.

### Corrections
1. Les espèces du pollinarium affichent **En émission** ou **Pas d'émission** au lieu de « Activé » et « Désactivé ».
2. Les entités créées par les versions 0.3.0 et 0.3.1 reprennent l'identifiant qui correspond à leur nom actuel. Par exemple, `sensor.air_et_pollens_qualite_de_l_air` devient `sensor.qualite_de_l_air_indice`, et `sensor.pollens_indice` devient `sensor.pollen_indice`. Un identifiant que vous avez choisi vous-même n'est jamais modifié. **Mettez à jour vos tableaux de bord et automatisations** qui utilisent les anciens identifiants : Home Assistant le signale dans **Réparations** quand une automatisation pointe vers une entité disparue.
3. La date de mise à jour de la qualité de l'air donne aussi l'heure de publication par Air Pays de la Loire, pour repérer les retards.
4. L'alerte pollen est lue correctement, quelle que soit la forme que lui donne Atmo Data (booléen, texte ou nombre).
5. Le README précise que les identifiants dépendent de la langue de Home Assistant, et corrige l'exemple de notification en anglais.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
