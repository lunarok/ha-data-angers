Data Angers **0.4.0**: Irigo public transport.

### New
1. **Irigo public transport**: a new module, to tick in **Configure**. Then add your stops with **Add Irigo stop** on the integration page: search by name, or the 15 stops closest to the address, then choose the lines and directions.
2. Each stop is a separate device ("Irigo Ralliement") with:
   - **Next departure**, all followed lines together, and the next 10 departures as an attribute;
   - one sensor per line and direction ("Line 8 → Beaucouzé Haute Roche"), with delay, real time, the next 3 departures and the official colours of the line;
   - **Disruption**, on when Irigo announces a disruption on a followed line, with the text and the link to the detour map, plus those of the next 7 days.
3. Real time every 60 seconds (GTFS-RT), only when a stop is followed. Stops that are not served (detour, incident) disappear from the next departures. If the real-time feed fails, the timetable takes over.
4. The timetable (GTFS, about 5 MB) is kept in `.storage/data_angers/` and only downloaded again when it changed (checked daily).
5. A stop that disappears from the timetable is reported in **Repairs**.

### Requirements
- Home Assistant **2026.3** or later.
- New dependency: `gtfs-realtime-bindings`, installed automatically by Home Assistant.
