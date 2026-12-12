Data Angers **0.3.0** : les modules Qualité de l'air et Pollens.

### Nouveautés
1. Appareil **Qualité de l'air** : l'indice de votre commune par Air Pays de la Loire (bon, moyen, dégradé, mauvais, très mauvais, extrêmement mauvais) et ses 5 sous-indices (PM2,5, PM10, O₃, NO₂, SO₂), avec la valeur numérique et la couleur officielle en attributs, aujourd'hui et demain. Sans compte.
2. Appareil **Pollens** : l'indice pollen de votre commune et le niveau de 6 pollens (aulne, bouleau, graminées, armoise, ambroisie, olivier) avec leur concentration modélisée, aujourd'hui et demain, par Atmo France. Il faut un **compte Atmo Data** gratuit, demandé quand vous activez le module.
3. Les Pollens indiquent aussi les **espèces en émission** au pollinarium sentinelle d'Angers, avec un capteur binaire par espèce cochée dans **Configurer**.
4. Si Atmo Data refuse le compte, Home Assistant vous demande de le saisir à nouveau (réauthentification).
5. Les capteurs du jour prennent les valeurs du lendemain à minuit.

### Bon à savoir
- Le pollinarium indique quelles espèces émettent maintenant à Angers (observation des jardiniers) ; l'indice est une prévision modélisée. Les deux se complètent.
- À partir du **5 janvier 2027**, l'indice national de qualité de l'air change (seuils abaissés, valeurs horaires). Les capteurs lisent le niveau à partir de la valeur numérique et restent lisibles.

### Sous le capot
- Les valeurs de qualité de l'air ont été comparées à l'API d'Air Pays de la Loire utilisée par airpl.org, et l'indice pollen à Atmo France.
- Les diagnostics incluent les niveaux de qualité de l'air et de pollens ; l'e-mail et le mot de passe Atmo Data sont masqués.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
