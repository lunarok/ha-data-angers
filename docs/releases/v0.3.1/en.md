Data Angers **0.3.1**: pollen levels, and a device of its own for pollen.

### New
1. **Pollen** becomes its own module and device, next to **Waste** and **Air quality** for the same place.
2. **Pollen index** of your commune and the level of 6 pollens (alder, birch, grass, mugwort, ragweed, olive) with their modelled concentration, today and tomorrow, from Atmo France (computed by Air Pays de la Loire). Attributes: responsible pollen, alert.
3. The pollen module needs a free **Atmo Data account**: the e-mail and password are asked when you enable it, and checked straight away. If Atmo Data refuses them later, Home Assistant asks you to type them again.

### Changes
- The pollinarium sensors ("species emitting", one binary sensor per ticked species) move from the air device to the **Pollen** device. Tick **Pollen** in **Configure** to keep them.
- The air device is now called **Air quality**, and its main sensors **Index** and **Index tomorrow**.

### Requirements
- Home Assistant **2026.3** or newer.
