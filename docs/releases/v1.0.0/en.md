Data Angers **1.0.0**: the first stable version. It adds the drop-off points and "Where to dispose of it?", and brings together everything since 0.1.

### New in 1.0
- **Drop-off points** device (once per place, nothing to set): distance to the closest glass, recycling, household waste, food waste and textile bin, with the address and the 5 closest bins in the attributes. Refreshed once a day.
- **Where to dispose of a waste** action (`data_angers.where_to_dispose`): searches the sorting guide of Angers Loire Métropole (173 kinds of waste), whatever the accents and plurals. It returns where the waste goes, what it becomes, how to avoid it and, with a place, the closest bin and the recycling centre.
- **Data Angers — Drop-off points** card: the closest bin of each type and a "Where to dispose of it?" search box.
- Drop-off points are offered when a place is created, next to waste, air quality and pollen.

### Everything 1.0 does
- **Place** (0.1): address from a zone, typed or picked on the map, checked against the address register of the metropolis.
- **Waste** (0.2): next collections, today and tomorrow sensors, calendar, recycling centre open or closed.
- **Air quality** (0.3) and **pollution episodes** (0.3.4): index and sub-indices, today and tomorrow, prefectoral procedures.
- **Pollen** (0.3.1): index and level of 6 pollens through Atmo Data, alert, Angers pollinarium.
- **Irigo public transport** (0.4): next departures in real time and disruptions, one device per stop.
- **Add device button** (0.5): one menu per place, settings per device.
- **Car parks** (0.6): free spaces in real time and occupancy.
- **Roadworks** (0.7): works of the City of Angers around the place or a zone, calendar and event.
- **One card per type of device**: Waste, Drop-off points, Air quality, Pollen, Irigo, Car parks, Roadworks.
- Everything in French and English: labels, documentation and release notes.

### Good to know
- The addresses of the bins are published in capitals without accents: they are shown as "Rue du Prieure".
- The sorting guide is written in French: search for "bouteille", "pile", "carton pizza".
- Nothing to do on an existing installation: entities and their IDs do not change.

### Requirements
- Home Assistant **2026.3** or later. After the update, reload the page (Ctrl+F5) if the card does not appear in the card picker.
