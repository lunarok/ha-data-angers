Data Angers **0.5.0**: one **Add device** button per place.

### New
- The module checkboxes are gone. On the integration page, **Add device** on a place opens a menu: **Waste**, **Air quality**, **Pollen** (once per place) and **Irigo stop** (as many as you like, without going through the options).
- Each device has its own settings, changed with its ⋮ button then **Reconfigure**: recycling centre (Waste), index and pollution episodes (Air quality), species followed (Pollen), lines and directions (Irigo stop).
- When a place is created, its first devices are still chosen in one step; the others can be added at any time.
- The Atmo Data account is asked once, the first time a device needs it (Pollen, or pollution episodes).

### Migration
- Places created before 0.5.0 are converted when Home Assistant starts: each ticked module becomes a device with the same settings, Irigo stops become devices of the place. Entities keep their IDs, names and history; dashboards and automations keep working.
- The **Configure** button of the place disappears: use **Reconfigure** on the device instead.
- Going back to 0.4.x after this update is not supported (the place would load without its devices).

### Requirements
- Home Assistant **2026.3** or later.
