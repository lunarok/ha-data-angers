Data Angers **0.7.0**: roadworks near your place or a zone, with their dashboard card.

### New
- **Roadworks** device: **Add device** on a place, then **Roadworks nearby**. It follows the works and events announced by the City of Angers (Info Travaux) within a radius of the place (1,000 m by default), or of a Home Assistant **zone** (work, school…). A place can follow several zones.
- Each Roadworks device has four entities: **Works in progress** (the list in the attributes: title, address, dates, impact on traffic, distance), **Upcoming works (7 days)**, **Traffic disrupted** (on when a work in progress slows down or diverts the traffic) and a **Calendar** of the works. Refreshed every hour.
- Event **`data_angers_new_works`** for each new work within the radius, to send a notification (example in the README).
- **Data Angers — Roadworks** card: the works in progress, closest first, coloured by their impact on traffic, with their address, end date and distance; then the works of the next 7 days.
- The zone and the radius are changed with the device's **Reconfigure** button.

### Good to know
- Only the City of Angers publishes its works: around a place in another commune, only the works inside Angers within the radius are found. Choose a zone or a larger radius in that case.

### Fixes
- A test of the place reconfiguration could fail now and then (timer left running); it waits for the reload to end.

### Requirements
- Home Assistant **2026.3** or later. After the update, reload the page (Ctrl+F5) if the card does not appear in the card picker.
