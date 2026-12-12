Data Angers **0.3.0**: the air and pollen module.

### New
1. **Air quality** of your commune, from Air Pays de la Loire: the index (good, medium, degraded, poor, very poor, extremely poor) and its 5 sub-indices (PM2.5, PM10, O₃, NO₂, SO₂), with the numeric value (1 to 6) and the official colour in attributes.
2. **Tomorrow's forecast** of the index; tomorrow's sub-indices are there too, disabled by default. Today's sensors switch to tomorrow's values at midnight.
3. **Pollen species in emission** at the pollinarium sentinelle of Angers (Parc Bellefontaine): the number of species, their names and groups in attributes, and when the pollinarium was last updated.
4. A **binary sensor per pollen species** you tick in **Configure** (birch, oak, grasses…; ragweed and olive are not among the 16 species of the pollinarium).

### Good to know
- The pollinarium tells **which species are releasing pollen now** in Angers, observed by gardeners. It is not a risk level nor a modelled concentration.
- From **5 January 2027**, the national air quality index changes (lower thresholds, hourly values). The sensors read the level from the numeric value and stay readable; a later version will follow the new format if the dataset changes.

### Under the hood
- The air quality and pollinarium answers are recorded as test fixtures; values were checked against the Air Pays de la Loire API used by airpl.org.
- Diagnostics include the air quality levels and the state of each pollen species.

### Requirements
- Home Assistant **2026.3** or newer.
