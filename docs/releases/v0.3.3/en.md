Data Angers **0.3.3**: fixes to the Air quality and Pollen modules.

### Fixes
1. Pollinarium species show **Emitting** or **Not emitting** instead of "On" and "Off".
2. Entities created by versions 0.3.0 and 0.3.1 get back the ID that matches their current name. For example, `sensor.air_and_pollen_air_quality` becomes `sensor.air_quality_index`, and `sensor.pollens_indice` (French) becomes `sensor.pollen_indice`. An ID you chose yourself is never changed. **Update the dashboards and automations** that use the old IDs: Home Assistant lists automations pointing to a missing entity under **Repairs**.
3. The last update of the air quality also gives the time Air Pays de la Loire published it, to spot late publications.
4. The pollen alert is read correctly whatever form Atmo Data gives it (boolean, text or number).
5. The README explains that entity IDs depend on the language of Home Assistant, and fixes the English notification example.

### Requirements
- Home Assistant **2026.3** or later.
