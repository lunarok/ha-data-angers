<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers for Home Assistant

🇫🇷 [Lire en français](README.fr.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)

A Home Assistant integration that brings together the everyday public data of **Angers Loire Métropole** (29 communes), from the open data portal [data.angers.fr](https://data.angers.fr).

> **Status: under development.** 0.3.0 adds the air and pollen module. Irigo public transport comes in 0.4.0.

## Features

| Module | Version | What you get |
|---|---|---|
| Location | 0.1 | Your address, from a Home Assistant zone, a typed address or a point on the map. Places outside Angers Loire Métropole are refused. |
| Waste | 0.2 | Next collection per category, "today" and "tomorrow" sensors, a collection calendar, the nearest recycling centre (open or closed). |
| Air and pollen | 0.3 | Air quality index and sub-indices (today and tomorrow), pollen species currently emitting in Angers. |
| Irigo public transport | 0.4 | Next departures at your stops (real time), disruptions. |
| Car parks, roadworks, low emission zone | 0.5 | Free spaces, nearby roadworks, whether you are inside the ZFE. |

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

## Air and pollen module

The **Air and pollen** device gathers:

| Entity | What it shows |
|---|---|
| Air quality / Air quality tomorrow | Index of your commune, from Air Pays de la Loire: good, medium, degraded, poor, very poor, extremely poor (or event). Attributes: numeric value (1 to 6), official colour, day, last update. |
| PM2.5, PM10, O₃, NO₂, SO₂ index | Sub-index of each pollutant today; the index is the worst of them. The same for tomorrow, disabled by default. |
| Pollen species in emission | Number of species releasing pollen now at the pollinarium sentinelle of Angers. Attributes: their names, their groups (tree, grass, herbaceous) and when the pollinarium was last updated. |
| *Species* pollen | On when the species releases pollen. Only for the species ticked in **Configure** (16 species: alder, hazel, birch, oak, cypress, ash, willow, grasses, plantain, mugwort…). |

- The index covers the commune of the address, for today and tomorrow; today's sensors switch to tomorrow's values at midnight. Data is refreshed every hour (air) and every 3 hours (pollen).
- The **pollinarium** is a garden at Parc Bellefontaine where gardeners watch the main allergenic plants of the area and note when each starts and stops releasing pollen. It tells **which species emit now in Angers**: not a risk level, not a measured or modelled concentration, and it has no ragweed or olive tree. For pollen levels, the [Atmo France](https://github.com/sebcaps/atmofrance) integration remains useful.
- From **5 January 2027** the national air quality index changes (lower thresholds, hourly values): expect more "degraded" days, which does not mean the air got worse.

Example, a notification when birch pollen starts:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.air_and_pollen_birch_pollen
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Birch pollen season has started in Angers."
```

## Data and licences

- Data: Angers Loire Métropole and the City of Angers, published on [data.angers.fr](https://data.angers.fr) under the [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Air quality: Air Pays de la Loire. Pollen: pollinarium sentinelle of Angers, Air Pays de la Loire, under the [ODbL](https://opendatacommons.org/licenses/odbl/).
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
