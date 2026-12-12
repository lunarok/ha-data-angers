Data Angers **0.2.0**: the waste module.

### New
1. **Next collection** sensors for household waste and recycling, with the next 3 dates, days left and holiday shifts in attributes.
2. **Today** and **tomorrow** binary sensors for each category, switching at midnight.
3. A **Collections calendar** with every collection of the next 12 months.
4. The **recycling centre**, the closest one or one chosen in **Configure**: open or closed (checked every minute), next opening or closing, today's hours.
5. Collection sectors follow the street and the house number: even and odd sides, number ranges, and separate holiday-week sectors. Streets the sector dataset lists without an identifier are matched by name.

### Under the hood
- Tests run on answers recorded from data.angers.fr; what the datasets really contain is documented in `docs/data-sources.md`.
- Diagnostics include the sectors found for the address and the next collection dates.

### Requirements
- Home Assistant **2026.3** or newer.
