Data Angers **0.2.0** : le module Déchets.

### Nouveautés
1. Capteurs **prochaine collecte** pour les ordures ménagères et le tri, avec les 3 prochaines dates, les jours restants et les décalages de jours fériés en attributs.
2. Capteurs binaires **aujourd'hui** et **demain** pour chaque catégorie, qui basculent à minuit.
3. Un **calendrier des collectes** avec toutes les collectes des 12 prochains mois.
4. La **déchèterie**, la plus proche ou celle choisie dans **Configurer** : ouverte ou fermée (vérifié chaque minute), prochaine ouverture ou fermeture, horaires du jour.
5. Les secteurs de collecte suivent la rue et le numéro : côtés pair et impair, plages de numéros et secteurs propres aux semaines de jours fériés. Les rues que le jeu des secteurs liste sans identifiant sont retrouvées par leur nom.

### Sous le capot
- Les tests tournent sur des réponses enregistrées de data.angers.fr ; ce que contiennent vraiment les jeux de données est décrit dans `docs/data-sources.fr.md`.
- Les diagnostics incluent les secteurs trouvés pour l'adresse et les prochaines dates de collecte.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
