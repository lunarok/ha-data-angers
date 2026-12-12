Data Angers **0.3.0** : le module Air et pollens.

### Nouveautés
1. **Qualité de l'air** de votre commune, par Air Pays de la Loire : l'indice (bon, moyen, dégradé, mauvais, très mauvais, extrêmement mauvais) et ses 5 sous-indices (PM2,5, PM10, O₃, NO₂, SO₂), avec la valeur numérique (1 à 6) et la couleur officielle en attributs.
2. La **prévision du lendemain** pour l'indice ; les sous-indices du lendemain existent aussi, désactivés par défaut. Les capteurs du jour prennent les valeurs du lendemain à minuit.
3. Les **pollens en émission** au pollinarium sentinelle d'Angers (parc de Bellefontaine) : le nombre d'espèces, leurs noms et groupes en attributs, et la date de dernière mise à jour du pollinarium.
4. Un **capteur binaire par espèce de pollen** cochée dans **Configurer** (bouleau, chêne, graminées… ; l'ambroisie et l'olivier ne font pas partie des 16 espèces du pollinarium).

### Bon à savoir
- Le pollinarium indique **quelles espèces émettent du pollen en ce moment** à Angers, d'après l'observation des jardiniers. Ce n'est ni un niveau de risque ni une concentration modélisée.
- À partir du **5 janvier 2027**, l'indice national de qualité de l'air change (seuils abaissés, valeurs horaires). Les capteurs lisent le niveau à partir de la valeur numérique et restent lisibles ; une prochaine version suivra le nouveau format si le jeu de données change.

### Sous le capot
- Les réponses de la qualité de l'air et du pollinarium sont enregistrées comme fixtures de test ; les valeurs ont été comparées à l'API d'Air Pays de la Loire utilisée par airpl.org.
- Les diagnostics incluent les niveaux de qualité de l'air et l'état de chaque espèce de pollen.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
