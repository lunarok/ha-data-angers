Data Angers **0.6.0**: car parks in real time, with their dashboard card.

### New
- **Car park** device: **Add device** on a place, then **Car park**. The 19 car parks run by ALTER in Angers are offered, the closest to the address first, with their capacity and distance. Follow as many as you like.
- Each car park has three entities: **Free spaces** (with capacity, address, disabled and charging spaces, maximum height, prices and link in the attributes), **Occupancy** (%) and **Full**. Refreshed every 5 minutes.
- **Data Angers — Car parks** card: choose one or more car parks; free spaces in large type, coloured by occupancy, with an occupancy bar and the capacity.

### Good to know
- The live data uses technical names, matched with the published descriptions by name. Berges de Maine, Château and Mitterrand Rennes have no description that fits for sure: they show their free spaces, without capacity or occupancy.
- Opening hours are not published on data.angers.fr, so they are not shown.

### Requirements
- Home Assistant **2026.3** or later. After the update, reload the page (Ctrl+F5) if the card does not appear in the card picker.
