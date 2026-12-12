Data Angers **1.1.0** : Data Angers répond dans Assist.

### Nouveautés
- Six intentions, en français et en anglais : **où jeter un déchet** (guide du tri, borne la plus proche, déchèterie, conseil), **prochaines collectes**, **prochains passages Irigo**, **places libres des parkings**, **travaux à proximité** et **qualité de l'air et pollen**.
- **Agents LLM** (OpenAI, Anthropic, Google, Ollama…) avec l'API Assist : chaque intention est un outil `data_angers__…`, appelé tout seul par l'agent. Rien à configurer.
- **Agent intégré sans LLM** : phrases prêtes à copier dans `config/custom_sentences/` (`docs/assist/custom_sentences/fr` et `en`), par exemple « où jeter une pile », « quand passent les poubelles », « prochain tram à Ralliement ».
- README : comment exposer les entités utiles à Assist.

### Changement
- Home Assistant **2026.10** minimum (au lieu de 2026.3) : c'est la version du système actuel d'outils LLM des intégrations.

### Bon à savoir
- Le guide du tri est en français : même en anglais, nommez le déchet en français (« pile », « bouteille »).
- Les noms des entités dans les réponses suivent la langue de Home Assistant.
