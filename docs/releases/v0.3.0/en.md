Data Angers **0.3.0**: the air quality and pollen modules.

### New
1. **Air quality** device: the index of your commune from Air Pays de la Loire (good, medium, degraded, poor, very poor, extremely poor) and its 5 sub-indices (PM2.5, PM10, O₃, NO₂, SO₂), with the numeric value and official colour in attributes, today and tomorrow. No account needed.
2. **Pollen** device: the pollen index of your commune and the level of 6 pollens (alder, birch, grass, mugwort, ragweed, olive) with their modelled concentration, today and tomorrow, from Atmo France. It needs a free **Atmo Data account**, asked when you enable the module.
3. Pollen also shows the **species in emission** at the pollinarium sentinelle of Angers, and a binary sensor for each species you tick in **Configure**.
4. If Atmo Data refuses the account, Home Assistant asks you to type it again (re-authentication).
5. Today's sensors switch to tomorrow's values at midnight.

### Good to know
- The pollinarium tells which species release pollen now in Angers (gardeners' observation); the index is a modelled forecast. They complement each other.
- From **5 January 2027**, the national air quality index changes (lower thresholds, hourly values). The sensors read the level from the numeric value and stay readable.

### Under the hood
- Air quality values were checked against the Air Pays de la Loire API used by airpl.org, and the pollen index against Atmo France.
- Diagnostics include the air quality and pollen levels; the Atmo Data e-mail and password are redacted.

### Requirements
- Home Assistant **2026.3** or newer.
