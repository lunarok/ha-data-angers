Data Angers **1.0.0** : première version stable. Elle ajoute les points d'apport et « Où jeter ? », et réunit tout ce qui est arrivé depuis la 0.1.

### Nouveautés de la 1.0
- Équipement **Points d'apport** (une fois par lieu, rien à régler) : distance jusqu'à la borne à verre, de tri, à ordures ménagères, à biodéchets et textile la plus proche, avec l'adresse et les 5 bornes les plus proches en attributs. Rafraîchi une fois par jour.
- Action **Où jeter un déchet ?** (`data_angers.where_to_dispose`) : recherche dans le guide du tri d'Angers Loire Métropole (173 déchets), sans tenir compte des accents ni des pluriels. Elle renvoie où va le déchet, ce qu'il devient, comment l'éviter et, avec un lieu, la borne la plus proche et la déchèterie.
- Carte **Data Angers — Drop-off points** : la borne la plus proche de chaque type et une recherche « Où jeter ? ».
- Points d'apport proposé dès la création d'un lieu, à côté des déchets, de la qualité de l'air et du pollen.

### Tout ce que fait la 1.0
- **Lieu** (0.1) : adresse depuis une zone, une saisie ou la carte, vérifiée dans le référentiel de la métropole.
- **Déchets** (0.2) : prochaines collectes, capteurs aujourd'hui et demain, calendrier, déchèterie ouverte ou fermée.
- **Qualité de l'air** (0.3) et **épisodes de pollution** (0.3.4) : indice et sous-indices, aujourd'hui et demain, procédures préfectorales.
- **Pollen** (0.3.1) : indice et niveau de 6 pollens via Atmo Data, alerte, pollinarium d'Angers.
- **Transports Irigo** (0.4) : prochains passages en temps réel et perturbations, un appareil par arrêt.
- **Bouton Ajouter un équipement** (0.5) : un menu par lieu, des réglages par appareil.
- **Parkings** (0.6) : places libres en temps réel et taux d'occupation.
- **Travaux** (0.7) : chantiers de la Ville d'Angers autour du lieu ou d'une zone, calendrier et événement.
- **Une carte par type d'appareil** : Déchets, Points d'apport, Qualité de l'air, Pollen, Irigo, Parkings, Travaux.
- Tout est en français et en anglais : libellés, documentation et notes de version.

### Bon à savoir
- Les adresses des bornes sont publiées en majuscules sans accents : elles s'affichent « Rue du Prieure ».
- Le guide du tri est rédigé en français : cherchez « bouteille », « pile », « carton pizza ».
- Aucun changement à prévoir pour une installation existante : les entités et leurs identifiants ne changent pas.

### Prérequis
- Home Assistant **2026.3** ou plus récent. Après la mise à jour, rechargez la page (Ctrl+F5) si la carte n'apparaît pas dans le choix des cartes.
