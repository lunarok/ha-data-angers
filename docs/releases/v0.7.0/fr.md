Data Angers **0.7.0** : les travaux près de votre lieu ou d'une zone, avec leur carte.

### Nouveautés
- Équipement **Travaux** : **Ajouter un équipement** sur un lieu, puis **Travaux à proximité**. Il suit les chantiers et événements annoncés par la Ville d'Angers (Info Travaux) dans un rayon autour du lieu (1 000 m par défaut), ou d'une **zone** Home Assistant (travail, école…). Un même lieu peut suivre plusieurs zones.
- Chaque appareil Travaux a quatre entités : **Chantiers en cours** (la liste en attributs : titre, adresse, dates, gêne pour la circulation, distance), **Chantiers à venir (7 jours)**, **Circulation perturbée** (allumé quand un chantier en cours ralentit ou dévie la circulation) et un **Calendrier** des chantiers. Rafraîchis toutes les heures.
- Événement **`data_angers_new_works`** pour chaque nouveau chantier dans le rayon, pour envoyer une notification (exemple dans le README).
- Carte **Data Angers — Roadworks** : les chantiers en cours, du plus proche au plus loin, colorés selon la gêne pour la circulation, avec leur adresse, leur date de fin et leur distance ; puis les chantiers des 7 prochains jours.
- La zone et le rayon se changent avec le bouton **Reconfigurer** de l'appareil.

### Bon à savoir
- Seule la Ville d'Angers publie ses chantiers : autour d'un lieu situé dans une autre commune, seuls les chantiers situés dans Angers et dans le rayon sont trouvés. Choisissez alors une zone ou un rayon plus grand.

### Corrections
- Un test de la reconfiguration du lieu échouait de temps en temps (minuterie restée active) ; il attend désormais la fin du rechargement.

### Prérequis
- Home Assistant **2026.3** ou plus récent. Après la mise à jour, rechargez la page (Ctrl+F5) si la carte n'apparaît pas dans le choix des cartes.
