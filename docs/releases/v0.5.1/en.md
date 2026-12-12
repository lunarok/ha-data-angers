Data Angers **0.5.1**: a dashboard card for Irigo stops.

### New
- **Data Angers — Irigo stop** card: choose a stop in the visual editor. One row per line and direction, in the line colours, with the next 3 departures: "3 min" within the hour, else the time, the delay or advance, and a mark when the time comes from real time.
- Untick **Group by line and direction** to list the next departures of all lines in order (up to 10).
- A banner shows each disruption in force on the followed lines: title, lines, end, link to the detour map.
- Minutes count down on their own, without waiting for the next refresh of the sensors.

### Requirements
- Home Assistant **2026.3** or later. After the update, reload the page (Ctrl+F5) if the card does not appear in the card picker.
