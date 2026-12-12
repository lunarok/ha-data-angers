<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers for Home Assistant

🇫🇷 [Lire en français](README.fr.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)

A Home Assistant integration that brings together the everyday public data of **Angers Loire Métropole** (29 communes), from the open data portal [data.angers.fr](https://data.angers.fr).

> **Status: under development.** 0.3.6 adds the Waste dashboard card. Irigo public transport comes in 0.4.0.

## Features

| Module | Version | What you get |
|---|---|---|
| Location | 0.1 | Your address, from a Home Assistant zone, a typed address or a point on the map. Places outside Angers Loire Métropole are refused. |
| Waste | 0.2 | Next collection per category, "today" and "tomorrow" sensors, a collection calendar, the nearest recycling centre (open or closed). |
| Air quality | 0.3 | Air quality index and sub-indices of your commune, today and tomorrow. |
| Pollution episodes | 0.3.4 | Prefectoral information and alert procedures of your department, today and tomorrow (free Atmo Data account). |
| Pollen | 0.3 | Pollen index of your commune and level of 6 pollens (free Atmo Data account), species emitting at the Angers pollinarium. |
| Irigo public transport | 0.4 | Next departures at your stops (real time), disruptions. |
| Car parks, roadworks, low emission zone | 0.5 | Free spaces, nearby roadworks, whether you are inside the ZFE. |
| Air quality and Pollen cards | 0.3.5 | Lovelace cards shipped with the integration, one per device: air quality and pollution episodes; pollen and pollinarium. |
| Waste card | 0.3.6 | Next collection of each bin, then the following ones, and the recycling centre (open or closed, today's hours). |
| Other dashboard cards | later | A card for the other types of device (Irigo…). |

Waste, Air quality and Pollen are devices of the same place. Irigo public transport will be another type of device, one per stop you follow.

## Installation

### With HACS (recommended)

1. In HACS, open the menu ⋮ → **Custom repositories**.
2. Add `https://github.com/lunarok/ha-data-angers` with the type **Integration**.
3. Search for **Data Angers**, install it, then restart Home Assistant.

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=lunarok&repository=ha-data-angers&category=integration)

### Manually

Copy `custom_components/data_angers` into the `custom_components` folder of your configuration, then restart Home Assistant.

Requires Home Assistant **2026.3** or later.

## Configuration

[![Open your Home Assistant instance and start setting up Data Angers.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=data_angers)

**Settings → Devices & services → Add integration → Data Angers**, then:

1. **Choose the location**:
   - a Home Assistant **zone** (Home by default),
   - a **typed address** (number, street, optional commune),
   - or a **point on the map**.

   For a zone or a point, the closest address (within 100 m) of the metropolitan address register is used.
2. **Confirm** the address found.
3. **Choose the modules** to enable. Each module creates its own device and makes no request when disabled.

The address is stored once and is never recalculated on its own: moving the zone later changes nothing. To change it, use **Reconfigure** on the integration. Modules can be changed at any time with **Configure**.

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
- The recycling centre is the closest one by default. Choose another in **Configure**.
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

The pollen module needs a free **Atmo Data account**: [request one](https://admindata.atmo-france.org/inscription-api) (Atmo France validates it within a few days). The username (chosen when signing up, not the e-mail address) and password are asked when you enable the module; if they stop working, Home Assistant offers to type them again.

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
| *Species* emitting | "Emitting" when the species releases pollen, else "Not emitting". Only for the species ticked in **Configure** (16 species: alder, hazel, birch, oak, cypress, ash, willow, grasses, plantain, mugwort…). |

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

## Dashboard cards

The integration ships one dashboard card per type of device, loaded automatically (nothing to add in **Resources**). In a dashboard: **Add card**, search for **Data Angers**, then pick the place. Each card finds the sensors of its device by itself; its title is the device name unless you set one.

- **Data Angers — Waste**: next collection of each bin (today, tomorrow, the day of the week or in how many days), the following dates, a tag when a collection is moved, and the recycling centre: open or closed, next opening or closing, today's hours.
- **Data Angers — Air quality**: index today and tomorrow in its official colour, each pollutant on a 6-level bar, and a banner when a pollution episode (information or alert) is announced.
- **Data Angers — Pollen**: index today and tomorrow, each pollen on a 6-level bar with its concentration, the pollen alert, and the species emitting at the Angers pollinarium.

```yaml
type: custom:data-angers-air-card   # or data-angers-pollen-card, data-angers-waste-card
entry: <the place, chosen in the visual editor>
show_tomorrow: true                 # air and pollen cards
show_pollinarium: true              # pollen card only
show_recycling_centre: true         # waste card only
```

After an update, reload the page (Ctrl+F5) if a card does not change.

## Data and licences

- Data: Angers Loire Métropole and the City of Angers, published on [data.angers.fr](https://data.angers.fr) under the [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Air quality: Air Pays de la Loire. Pollen index: "Source : Atmo France / AASQA" (Air Pays de la Loire), via Atmo Data, under the [ODbL](https://opendatacommons.org/licenses/odbl/). Pollinarium sentinelle of Angers: Air Pays de la Loire, under the ODbL.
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
2. To publish: **Actions → Release → Run workflow** on `main`, nothing to type. The workflow reads the version from `manifest.json`, runs the full validation, tags `vX.Y.Z` and publishes the release with the notes and `data_angers.zip`, which HACS installs. A version with a suffix (`0.2.0-beta.1`) is published as a pre-release; tick *draft* to review the notes before publishing.
