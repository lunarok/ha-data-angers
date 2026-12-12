<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers for Home Assistant

🇫🇷 [Lire en français](README.fr.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)

A Home Assistant integration that brings together the everyday public data of **Angers Loire Métropole** (29 communes), from the open data portal [data.angers.fr](https://data.angers.fr).

**Status: stable (1.0).** Waste, drop-off points and "where to dispose of it?", air quality, pollution episodes, pollen, Irigo stops, car parks and roadworks, each with its dashboard card, in French and English. See the [release notes](https://github.com/lunarok/ha-data-angers/releases) for what changed since 0.1.


## Features

| Module | Version | What you get |
|---|---|---|
| Location | 0.1 | Your address, from a Home Assistant zone, a typed address or a point on the map. Places outside Angers Loire Métropole are refused. |
| Waste | 0.2 | Next collection per category, "today" and "tomorrow" sensors, a collection calendar, the nearest recycling centre (open or closed). |
| Drop-off points | 1.0 | Closest glass, recycling, household waste, food waste and textile bins in the street, with their distance. |
| Where to dispose of it? | 1.0 | An action that searches the sorting guide of the metropolis (where a waste goes, what it becomes), with the closest bin; a search box in the drop-off card. |
| Air quality | 0.3 | Air quality index and sub-indices of your commune, today and tomorrow. |
| Pollution episodes | 0.3.4 | Prefectoral information and alert procedures of your department, today and tomorrow (free Atmo Data account). |
| Pollen | 0.3 | Pollen index of your commune and level of 6 pollens (free Atmo Data account), species emitting at the Angers pollinarium. |
| Irigo public transport | 0.4 | Next departures at your stops (real time), disruptions on your lines. |
| Add device button | 0.5 | One button per place to add waste, air quality, pollen or as many Irigo stops as you like; each device has its own settings. |
| Car parks | 0.6 | Free spaces in real time, occupancy and "full" for the car parks you choose, with their dashboard card. |
| Roadworks | 0.7 | Works and events of the City of Angers near the place or a zone (work, school…): in progress, upcoming, impact on traffic, a calendar and an event for each new work, with their dashboard card. |
| Air quality and Pollen cards | 0.3.5 | Lovelace cards shipped with the integration, one per device: air quality and pollution episodes; pollen and pollinarium. |
| Waste card | 0.3.6 | Next collection of each bin, then the following ones, and the recycling centre (open or closed, today's hours). |
| Irigo card | 0.5.1 | Next departures of a stop by line, in the line colours, real time and disruptions. |
| Assist | 1.1 | Answers in Assist: where to dispose of a waste, next collections, departures, car parks, roadworks, air and pollen; tools for LLM agents, sentences for the built-in agent. |
| Drop-off points card | 1.0 | Closest bin of each type, and the "Where to dispose of it?" search. |

Waste, Drop-off points, Air quality and Pollen are devices of the same place. Irigo stops, car parks and roadworks are other types of devices, as many as you like.

## Installation

### With HACS (recommended)

1. In HACS, open the menu ⋮ → **Custom repositories**.
2. Add `https://github.com/lunarok/ha-data-angers` with the type **Integration**.
3. Search for **Data Angers**, install it, then restart Home Assistant.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=lunarok&repository=ha-data-angers&category=integration)

### Manually

Copy `custom_components/data_angers` into the `custom_components` folder of your configuration, then restart Home Assistant.

Requires Home Assistant **2026.10** or later.

## Configuration

[![Open your Home Assistant instance and start setting up Data Angers.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=data_angers)

**Settings → Devices & services → Add integration → Data Angers**, then:

1. **Choose the location**:
   - a Home Assistant **zone** (Home by default),
   - a **typed address** (number, street, optional commune),
   - or a **point on the map**.

   For a zone or a point, the closest address (within 100 m) of the metropolitan address register is used.
2. **Confirm** the address found.
3. **Choose the first devices** of the place (waste, drop-off points, air quality, pollution episodes, pollen). Each one makes no request when it is not there.

The address is stored once and is never recalculated on its own: moving the zone later changes nothing. To change it, use **Reconfigure** on the integration.

### Devices of a place

On the integration page, the **Add device** button of the place opens a menu: **Waste**, **Drop-off points**, **Air quality**, **Pollen** (once per place), **Irigo stop**, **Car park** and **Roadworks** (as many as you like). The settings of a device (recycling centre, pollution episodes, pollen species, lines of a stop, zone and radius of roadworks) are changed with its ⋮ button, then **Reconfigure**. Deleting a device removes its entities.

Places created before 0.5.0 are converted when Home Assistant starts: each ticked module becomes a device with the same settings, and entities keep their IDs and history.

## Waste module

The **Waste** device gathers:

| Entity | What it shows |
|---|---|
| Next household waste collection / Next recycling collection | Date of the next collection (today included). Attributes: the next 3 dates, days left, whether the day is shifted by a public holiday, the sector names. |
| Household waste today / tomorrow, Recycling today / tomorrow | On when there is a collection that day. They switch at midnight. |
| Collections (calendar) | Every collection of the next 12 months, as all-day events. |
| Recycling centre open | Whether the recycling centre is open now (checked every minute). Attributes: name, address, phone, position and today's hours. |
| Recycling centre next change | Next opening when closed, next closing when open. |

- The collection sectors come from the street and the house number: even and odd sides, number ranges, and the holiday weeks are all taken into account. A street served only by a voluntary drop-off point (PAV) gets no collection entity.
- Public holiday shifts are already in the calendar published by the metropolis: the sensors follow them with nothing to configure.
- The recycling centre is the closest one by default. Choose another with **Reconfigure** on the Waste device.
- Data is refreshed every 6 hours (calendar) and every 24 hours (recycling centre hours).

Example, a reminder the evening before:

```yaml
triggers:
  - trigger: time
    at: "19:00:00"
conditions:
  - condition: state
    entity_id: binary_sensor.waste_recycling_tomorrow
    state: "on"
actions:
  - action: notify.notify
    data:
      message: "Put the recycling bin out tonight."
```

## Drop-off points and "Where to dispose of it?"

The **Drop-off points** device (once per place, nothing to set) gives the closest bins in the street, from the data of Angers Loire Métropole:

| Entity | What it shows |
|---|---|
| Nearest glass bin, Nearest recycling bin, Nearest household waste bin, Nearest food waste bin, Nearest textile bin | Distance to the closest bin of that type, in metres, as the crow flies. Attributes: address, commune, position, and the 5 closest bins (address, commune, distance, position), to show them on a map. |

- 1,025 sites for glass, recycling, household waste and food waste (updated every day by the metropolis), and 122 textile bins. Refreshed once a day.
- Addresses are published in capitals without accents ("RUE DU PRIEURE"): they are shown as "Rue du Prieure".

**Action `data_angers.where_to_dispose`** ("Où jeter un déchet ?"): it searches the sorting guide of the metropolis (173 kinds of waste) and returns, for each match, where it goes, what it becomes and how to avoid it. The words are in French; accents and plurals do not matter ("bouteilles", "oeuf", "carton pizza"). With a place (`config_entry_id`), each answer adds the closest drop-off bin where it can go and, when it goes to the recycling centre, the one of the Waste device.

```yaml
action: data_angers.where_to_dispose
data:
  query: bouteille en verre
  config_entry_id: <the place>
response_variable: answer
```

Answer: `items`, each with `product`, `category`, `destination` (text of the guide, in French), `destinations` (keys: `recycling`, `glass`, `biowaste`, `compost`, `household`, `recycling_centre`, `shops`, `associations`, `pharmacy`, `optician`, `firewood`, `garage`, `specialist`, `textile`), `future`, `tip`, `nearest` (type, address, commune, distance, position) and `recycling_centre`. The guide is read once a day.

## Air quality module

The **Air quality** device gathers:

| Entity | What it shows |
|---|---|
| Index / Index tomorrow | Index of your commune, from Air Pays de la Loire: good, medium, degraded, poor, very poor, extremely poor (or event). Attributes: numeric value (1 to 6), official colour, day, last update. |
| PM2.5, PM10, O₃, NO₂, SO₂ index | Sub-index of each pollutant today; the index is the worst of them. The same for tomorrow, disabled by default. |
| Index value | Today's index as a number (1 to 6), with long-term statistics for history graphs. Disabled by default. |

- The index covers the commune of the address; today's sensors switch to tomorrow's values at midnight. Refreshed every hour, no account needed.
- From **5 January 2027** the national index changes (lower thresholds, hourly values): expect more "degraded" days, which does not mean the air got worse.

## Pollution episodes module

When pollution exceeds a threshold, the prefect starts an **information and recommendation** procedure, or an **alert** procedure, for the department. This module, which needs a free Atmo Data account (see the Pollen module), adds to the **Air quality** device:

| Entity | What it shows |
|---|---|
| Pollution episode / Pollution episode tomorrow | "Episode" when a procedure applies, else "No episode". Attributes: procedure (none, information and recommendation, alert on persistence, alert), pollutants concerned (o3, pm10, no2…), department, day, update. |

- Procedures are decided by department (Maine-et-Loire for Angers Loire Métropole) by Air Pays de la Loire and the prefecture. Refreshed every hour.

## Pollen module

The pollen module needs a free **Atmo Data account**: [request one](https://admindata.atmo-france.org/inscription-api) (Atmo France validates it within a few days). The username (chosen when signing up, not the e-mail address) and password are asked when you add the Pollen device, or tick pollution episodes; if they stop working, Home Assistant offers to type them again.

The **Pollen** device gathers:

| Entity | What it shows |
|---|---|
| Index / Index tomorrow | Pollen index of your commune (Atmo France, computed by Air Pays de la Loire): very low, low, moderate, high, very high, extremely high. Attributes: value (1 to 6), responsible pollen (empty at "very low": Atmo France then names all six), alert, source, day, update. |
| Alder, birch, grass, mugwort, ragweed, olive index | Level of each pollen today, with the modelled concentration and its unit (grains/m³) as attributes. The same for tomorrow, disabled by default. |
| Index day after tomorrow | The same index two days ahead. Disabled by default. |
| Index value | Today's index as a number (1 to 6), with long-term statistics. Disabled by default. |
| Alder, birch, grass, mugwort, ragweed, olive concentration | Today's modelled concentration in grains/m³, with long-term statistics to follow a pollen season. |
| Alert | "Alert" when Atmo France raises a pollen alert today for your commune. |
| Species emitting | Number of species releasing pollen now at the pollinarium sentinelle of Angers (Parc Bellefontaine). Attributes: their names, groups and when the pollinarium was last updated. |
| *Species* emitting | "Emitting" when the species releases pollen, else "Not emitting". Only for the species ticked with **Reconfigure** on the Pollen device (16 species: alder, hazel, birch, oak, cypress, ash, willow, grasses, plantain, mugwort…). |

- The two sources complement each other: the **index** is a modelled forecast by commune (today, tomorrow); the **pollinarium** tells which species gardeners see releasing pollen now in Angers, often before the index rises.
- Refreshed every hour (index) and every 3 hours (pollinarium).

Example, a notification when birch pollen starts. Entity IDs follow the language of Home Assistant when they are created, and species keep their French name (Bouleau): in French, the ID is `binary_sensor.pollen_bouleau_en_emission`. Check yours in **Settings → Devices & services → Entities**.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.pollen_bouleau_emitting
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Birch pollen season has started in Angers."
```

## Irigo public transport module

The Irigo public transport module follows the stops you choose. Each stop is a **separate device** ("Irigo Ralliement") of the place: you can follow as many as you like, close to the address or not.

1. On the integration page, click **Add device** on the place, then **Irigo stop**.
2. Type part of the stop name, or leave it empty to see the 15 stops closest to the address, with their lines and distance.
3. Tick the lines and directions to follow. If all are ticked, new lines serving the stop will be followed too.

Change the followed lines with the ⋮ button of the stop, then **Reconfigure**.

Each stop device gathers:

| Entity | What it shows |
|---|---|
| Next departure | Time of the next departure, all followed lines together. Attributes: line, destination, scheduled time, delay (min), real time, and the next 10 departures. |
| Line *8 → Beaucouzé Haute Roche* | One per line and direction: time of the next departure. Attributes: delay, real time, the next 3 departures, official name and colours of the line. |
| Disruption | "Problem" when Irigo announces a disruption in force on a followed line (detour, modified service…). Attributes: title, text, link to the detour map, lines, start and end of each current disruption, then those of the next 7 days. |

- **Timetable**: the theoretical timetable (GTFS) is downloaded once (about 5 MB), kept in `.storage/data_angers/` and checked once a day: it is only downloaded again when it changed. Only the times of the followed stops are kept in memory.
- **Real time**: every 60 seconds, and only when at least one stop is followed. A departure is marked "real time" when the bus or tram is on the road or its time changed; otherwise it is the scheduled time. Stops that are not served (detour, incident) disappear from the next departures.
- If the real-time feed fails, the sensors go on with the timetable (attribute `realtime_feed` false).
- If a stop disappears from the timetable (new network), Home Assistant reports it in **Repairs**: delete it and add the one that replaces it.

Example, a notification at 7:30 when the bus is more than 5 minutes late:

```yaml
triggers:
  - trigger: time
    at: "07:30:00"
conditions:
  - condition: template
    value_template: "{{ state_attr('sensor.irigo_rouairie_line_8_les_ponts_de_ce_moulin_marcille', 'delay') | int(0) > 5 }}"
actions:
  - action: notify.notify
    data:
      message: >
        Line 8: {{ state_attr('sensor.irigo_rouairie_line_8_les_ponts_de_ce_moulin_marcille', 'delay') }} min late.
```

## Car parks

Each car park you follow is a **separate device** of the place ("Parking du Ralliement"), with its free spaces in real time. The 19 car parks run by ALTER in Angers are available.

1. On the integration page, click **Add device** on the place, then **Car park**.
2. Pick the car park: the list starts with the closest ones to the address, with their capacity and distance.

| Entity | What it shows |
|---|---|
| Free spaces | Number of free spaces. Attributes: capacity, address, position, disabled and charging spaces, maximum height (m), prices (1 h, 2 h, 24 h, in €, as published), link, time of the last data. |
| Occupancy | Share of the spaces taken (%). Only for car parks whose capacity is published. |
| Full | "Full" when no space is free. |

- **Refresh**: every 5 minutes (the portal updates the data every minute).
- **Names**: the live data uses technical names ("Saint Laud 2"). They are matched with the description of the car park ("Parking St Laud II") by name. Three car parks have no description that fits for sure (Berges de Maine, Château, Mitterrand Rennes): they show their free spaces, without capacity or occupancy.
- If a car park leaves the live data, its sensors become unavailable.

Example, a notification when the car park is almost full:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.parking_du_ralliement_free_spaces
    below: 20
actions:
  - action: notify.notify
    data:
      message: "Ralliement: {{ states('sensor.parking_du_ralliement_free_spaces') }} spaces left."
```

## Roadworks

A **Roadworks** device follows the works and events announced by the City of Angers ([Info Travaux](https://data.angers.fr/explore/dataset/info-travaux/)) within a radius of the place, or of a Home Assistant **zone** (work, school, a relative…). A place can follow several zones.

1. On the integration page, click **Add device** on the place, then **Roadworks nearby**.
2. Leave **Zone** empty to follow the place, or choose a zone. Set the **Radius** (1,000 m by default, from 100 m to 10 km).

| Entity | What it shows |
|---|---|
| Works in progress | Number of works in progress within the radius. Attributes: the list of works (title, description, address, start, end, impact on traffic `normal`/`slow`/`deviated`, tramway, event, distance in m, position), closest first, the radius and the point followed. |
| Upcoming works (7 days) | Works starting within 7 days, soonest first, same attributes. |
| Traffic disrupted | On when a work in progress slows down or diverts the traffic. Attribute `traffic`: the worst impact. |
| Calendar | Each work from its start to its end, with its address and description. |

- **Only the City of Angers** publishes its works: around Beaucouzé, Avrillé or Trélazé, only the works inside Angers within the radius are found. Choose a zone or a larger radius if the place is outside Angers.
- **Refresh**: every hour. If the zone is deleted, the entities become unavailable.
- **Event** `data_angers_new_works`, fired for each work that appears within the radius (not for those already known at startup). Data: `device`, `config_entry_id`, `id`, `title`, `description`, `address`, `start`, `end`, `traffic`, `tramway`, `event`, `distance`, `latitude`, `longitude`.

Example, a notification for each new work that diverts the traffic:

```yaml
triggers:
  - trigger: event
    event_type: data_angers_new_works
    event_data:
      traffic: deviated
actions:
  - action: notify.notify
    data:
      message: >-
        New works ({{ trigger.event.data.device }}): {{ trigger.event.data.title }},
        {{ trigger.event.data.distance }} m away, from
        {{ as_timestamp(trigger.event.data.start) | timestamp_custom('%d/%m %H:%M') }}.
```

## Assist (voice and chat)

Data Angers answers questions in Assist, in French and English. Six intents read the devices of your places:

| Question (examples) | Answer |
|---|---|
| "Où jeter une pile ?" / "Where do I throw a pile?" | Where the waste goes (sorting guide), the closest bin, the recycling centre and a tip. |
| "Quand passent les poubelles ?" / "When are the bins collected?" | Next collection of each bin (or of the bin named). |
| "Prochain tram à Ralliement" / "Next tram at Ralliement" | Next 3 departures at the followed stops (or the stop named). |
| "Combien de places au parking Mail ?" | Free spaces of the followed car parks (or the one named). |
| "Y a-t-il des travaux près de chez moi ?" | Works in progress and within 7 days, traffic disrupted. |
| "Quelle est la qualité de l'air ?" | Air quality today and tomorrow, pollen, alerts. |

- **With an LLM agent** (OpenAI, Anthropic, Google, Ollama…) using the **Assist** API: nothing to do. Each intent is a tool (`data_angers__where_to_dispose`, `data_angers__next_collection`, `data_angers__next_departure`, `data_angers__parking`, `data_angers__works`, `data_angers__air_pollen`) that the agent calls when it needs it.
- **With the built-in Home Assistant agent** (no LLM): an integration cannot add sentences to it. Copy [`docs/assist/custom_sentences/fr/data_angers.yaml`](docs/assist/custom_sentences/fr/data_angers.yaml) (and [`en`](docs/assist/custom_sentences/en/data_angers.yaml)) to `config/custom_sentences/fr/` (`en/`), then restart Home Assistant. Adapt the sentences as you like.
- **Entities**: Home Assistant only exposes a few kinds of sensors to Assist by default (temperature, humidity, PM…). The intents above do not need it. To also let Assist read the entities themselves, expose them in **Settings → Voice assistants → Expose**; the most useful ones are the next collections, "Household waste tomorrow", the next departure of each stop, the free spaces of each car park and "Traffic disrupted". Their names include the device name ("Waste Next recycling collection"), which keeps them clear.

## Dashboard cards

The integration ships one dashboard card per type of device, loaded automatically (nothing to add in **Resources**). In a dashboard: **Add card**, search for **Data Angers**, then pick the place. Each card finds the sensors of its device by itself; its title is the device name unless you set one.

- **Data Angers — Waste**: next collection of each bin (today, tomorrow, the day of the week or in how many days), the following dates, a tag when a collection is moved, and the recycling centre: open or closed, next opening or closing, today's hours.
- **Data Angers — Air quality**: index today and tomorrow in its official colour, each pollutant on a 6-level bar, and a banner when a pollution episode (information or alert) is announced.
- **Data Angers — Pollen**: index today and tomorrow, each pollen on a 6-level bar with its concentration, the pollen alert, and the species emitting at the Angers pollinarium.
- **Data Angers — Car parks** (choose one or more car parks): free spaces in large type, coloured by occupancy (green, orange from 70 %, red from 90 % or when full), with a bar of the occupancy and the capacity.
- **Data Angers — Drop-off points**: the closest bin of each type with its address and distance, and a **Where to dispose of it?** search box that calls the action above and shows where each waste goes and the closest bin.
- **Data Angers — Roadworks** (choose the Roadworks device): the works in progress, closest first, with an icon and colour for their impact on traffic (grey normal, orange slow, red closed or diverted), their address, end date and distance, a tag for the tramway and events; then the works of the next 7 days.
- **Data Angers — Irigo stop** (choose the stop rather than the place): one row per line and direction in the line colours, with its next 3 departures ("3 min" within the hour, else the time), the delay or advance and a real-time mark; or, unticking **Group by line and direction**, the next departures of all lines in order. A banner shows each disruption in force (lines, end, link to the detour map).

```yaml
type: custom:data-angers-air-card   # or data-angers-pollen-card, data-angers-waste-card
entry: <the place, chosen in the visual editor>
show_tomorrow: true                 # air and pollen cards
show_pollinarium: true              # pollen card only
show_recycling_centre: true         # waste card only
```

```yaml
type: custom:data-angers-irigo-card
device: <the stop, chosen in the visual editor>
by_line: true          # false: all lines together, in order
count: 6               # departures shown (3 at most per line)
show_disruption: true
```

```yaml
type: custom:data-angers-parking-card
devices:               # the car parks, chosen in the visual editor
  - <device>
show_capacity: true    # occupancy bar and capacity
```

```yaml
type: custom:data-angers-dropoff-card
entry: <the place, chosen in the visual editor>
show_search: true      # the "Where to dispose of it?" search box
```

```yaml
type: custom:data-angers-works-card
device: <the Roadworks device, chosen in the visual editor>
show_upcoming: true    # works of the next 7 days
limit: 5               # works shown per list
```

After an update, reload the page (Ctrl+F5) if a card does not change.

## Data and licences

- Data: Angers Loire Métropole and the City of Angers, published on [data.angers.fr](https://data.angers.fr) under the [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Air quality: Air Pays de la Loire. Pollen index: "Source : Atmo France / AASQA" (Air Pays de la Loire), via Atmo Data, under the [ODbL](https://opendatacommons.org/licenses/odbl/). Pollinarium sentinelle of Angers: Air Pays de la Loire, under the ODbL. Irigo timetable and real time: Angers Loire Métropole / Irigo (RATP Dev), through the dataset `angers-loire-metropole-horaires-reseau-irigo-gtfs-rt`. Car parks: free spaces by ALTER (`parking-angers`, under the ODbL), descriptions by the City of Angers (`angers_stationnement`). Roadworks: City of Angers, Info Travaux (`info-travaux`, under the ODbL). Drop-off points and sorting guide: Angers Loire Métropole (`point-apport-volontaire-dechets`, `points-dapport-volontaire-textile`, `nomenclature-des-dechets`, under the ODbL).
- This integration is **not** an official product of Angers Loire Métropole.
- Code: [GPL-3.0](LICENSE). Icon and logo: original artwork of this project, under the same licence (sources in [`docs/brand`](docs/brand)).

## Troubleshooting

- **"No address of Angers Loire Métropole within 100 m"**: the point is outside the 29 communes, or in an area with no address nearby. Type the address instead.
- **No collection entity, or an unexpected date**: the diagnostics list the sectors found for the address. Compare them with the calendar on the Angers Loire Métropole website and open an issue.
- Download the **diagnostics** from the integration page when opening an issue. Addresses and coordinates are redacted.

## Development

```bash
python3.14 -m venv .venv && . .venv/bin/activate
pip install -r requirements_test.txt ruff
pytest
ruff check . && ruff format --check .
```

Tests run without network access, on recorded answers of the portal.

### Releasing

1. Each pull request that changes the integration targets the next version: it bumps `version` in `manifest.json` if the current one is already released, and adds its lines to `docs/releases/vX.Y.Z/en.md` and `fr.md`. A check on the pull request enforces both.
2. Merging such a pull request into `main` publishes the release by itself (the version in `manifest.json` has no tag yet). To publish by hand, for example as a *draft*: **Actions → Release → Run workflow** on `main`, nothing to type. The workflow reads the version from `manifest.json`, runs the full validation, tags `vX.Y.Z` and publishes the release with the notes and `data_angers.zip`, which HACS installs. A version with a suffix (`0.2.0-beta.1`) is published as a pre-release; tick *draft* to review the notes before publishing.
