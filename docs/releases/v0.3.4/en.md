Data Angers **0.3.4**: pollution episodes and pollen alert.

### New
1. **Pollution episodes**: a new module, to tick in **Configure**, adds the "Pollution episode" and "Pollution episode tomorrow" sensors to the Air quality device. They tell whether the prefect started an information and recommendation or an alert procedure in the department, and for which pollutants. It uses the same Atmo Data account as the Pollen module.
2. **Pollen alert**: an "Alert" binary sensor on the Pollen device, easier to use in an automation than the attribute of the index.
3. Pollen index: new `source` attribute. Taxa: new `concentration_unit` attribute (grains/m³).

### Changes
- The `responsible` attribute of the pollen index is empty when the index is "very low". At that level Atmo France names all six pollens, which means nothing.

### Requirements
- Home Assistant **2026.3** or later.
- A free Atmo Data account for the Pollen and Pollution episodes modules.
