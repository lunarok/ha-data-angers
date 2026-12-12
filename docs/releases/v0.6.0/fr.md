Data Angers **0.6.0** : les parkings en temps réel, avec leur carte.

### Nouveautés
- Équipement **Parking** : **Ajouter un équipement** sur un lieu, puis **Parking**. Les 19 parkings gérés par ALTER à Angers sont proposés, du plus proche au plus loin de l'adresse, avec leur capacité et leur distance. Suivez-en autant que vous voulez.
- Chaque parking a trois entités : **Places libres** (avec en attributs capacité, adresse, places PMR et avec recharge, hauteur maximale, tarifs et lien), **Taux d'occupation** (%) et **Complet**. Rafraîchies toutes les 5 minutes.
- Carte **Data Angers — Car parks** : choisissez un ou plusieurs parkings ; places libres en grand, colorées selon l'occupation, avec une barre du taux d'occupation et la capacité.

### Bon à savoir
- Les données en temps réel utilisent des noms techniques, rapprochés des descriptions publiées par le nom. Berges de Maine, Château et Mitterrand Rennes n'ont pas de description qui corresponde à coup sûr : ils affichent leurs places libres, sans capacité ni taux d'occupation.
- Les horaires d'ouverture ne sont pas publiés sur data.angers.fr : ils ne sont pas affichés.

### Prérequis
- Home Assistant **2026.3** ou plus récent. Après la mise à jour, rechargez la page (Ctrl+F5) si la carte n'apparaît pas dans le choix des cartes.
