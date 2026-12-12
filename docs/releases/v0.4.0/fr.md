Data Angers **0.4.0** : transports Irigo.

### Nouveautés
1. **Transports Irigo** : un nouveau module, à cocher dans **Configurer**. Ajoutez ensuite vos arrêts avec **Ajouter un arrêt Irigo** sur la page de l'intégration : recherche par nom, ou les 15 arrêts les plus proches de l'adresse, puis choix des lignes et directions.
2. Chaque arrêt est un appareil à part (« Irigo Ralliement ») avec :
   - **Prochain départ**, toutes lignes suivies confondues, et les 10 prochains départs en attribut ;
   - un capteur par ligne et direction (« Ligne 8 → Beaucouzé Haute Roche »), avec retard, temps réel, 3 prochains départs et couleurs officielles de la ligne ;
   - **Perturbation**, allumé quand Irigo annonce une perturbation sur une ligne suivie, avec le texte et le lien vers le plan de déviation, plus celles des 7 prochains jours.
3. Temps réel toutes les 60 secondes (GTFS-RT), seulement si un arrêt est suivi. Les arrêts non desservis (déviation, incident) disparaissent des prochains départs. Si le flux temps réel tombe, les horaires théoriques prennent le relais.
4. Les horaires théoriques (GTFS, environ 5 Mo) sont gardés dans `.storage/data_angers/` et ne sont téléchargés à nouveau que s'ils ont changé (vérification quotidienne).
5. Un arrêt qui disparaît des horaires est signalé dans **Réparations**.

### Prérequis
- Home Assistant **2026.3** ou plus récent.
- Nouvelle dépendance : `gtfs-realtime-bindings`, installée automatiquement par Home Assistant.
