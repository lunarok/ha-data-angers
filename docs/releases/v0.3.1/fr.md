Data Angers **0.3.1** : les niveaux de pollen, et un appareil à part pour les pollens.

### Nouveautés
1. Les **Pollens** deviennent un module et un appareil à part, à côté des **Déchets** et de la **Qualité de l'air** du même lieu.
2. **Indice pollen** de votre commune et niveau de 6 pollens (aulne, bouleau, graminées, armoise, ambroisie, olivier) avec leur concentration modélisée, aujourd'hui et demain, par Atmo France (calculé par Air Pays de la Loire). Attributs : pollens responsables, alerte.
3. Le module Pollens demande un **compte Atmo Data** gratuit : l'e-mail et le mot de passe sont demandés à l'activation et vérifiés aussitôt. Si Atmo Data les refuse plus tard, Home Assistant vous propose de les saisir à nouveau.

### Changements
- Les capteurs du pollinarium (« espèces en émission », un capteur binaire par espèce cochée) passent de l'appareil air à l'appareil **Pollens**. Cochez **Pollens** dans **Configurer** pour les garder.
- L'appareil air s'appelle désormais **Qualité de l'air**, et ses capteurs principaux **Indice** et **Indice demain**.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
