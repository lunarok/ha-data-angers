<p align="center"><img src="custom_components/data_angers/brand/logo.png" alt="Data Angers" width="380"></p>

# Data Angers for Home Assistant

🇫🇷 [Lire en français](README.fr.md)

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)
[![Validate](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/validate.yml)
[![Tests](https://github.com/lunarok/ha-data-angers/actions/workflows/tests.yml/badge.svg)](https://github.com/lunarok/ha-data-angers/actions/workflows/tests.yml)

A Home Assistant integration that brings together the everyday public data of **Angers Loire Métropole** (29 communes), from the open data portal [data.angers.fr](https://data.angers.fr).

> **Status: under development (0.1 in progress).** Only the location setup is available for now. The waste module is next.

## Features

| Module | Version | What you get |
|---|---|---|
| Location | 0.1 | Your address, from a Home Assistant zone, a typed address or a point on the map. Places outside Angers Loire Métropole are refused. |
| Waste | 0.1 | Next collection per category, "today" and "tomorrow" sensors, a collection calendar, the nearest recycling centre (open or closed). |
| Air and pollen | 0.2 | Air quality index and sub-indices (today and tomorrow), pollen species currently emitting in Angers. |
| Irigo public transport | 0.3 | Next departures at your stops (real time), disruptions. |
| Car parks, roadworks, low emission zone | 0.4 | Free spaces, nearby roadworks, whether you are inside the ZFE. |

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

## Data and licences

- Data: Angers Loire Métropole and the City of Angers, published on [data.angers.fr](https://data.angers.fr) under the [Licence Ouverte / Etalab](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Air quality: Air Pays de la Loire. Pollen: pollinarium sentinelle of Angers.
- This integration is **not** an official product of Angers Loire Métropole.
- Code: [GPL-3.0](LICENSE). Icon and logo: original artwork of this project, under the same licence (sources in [`docs/brand`](docs/brand)).

## Troubleshooting

- **"No address of Angers Loire Métropole within 100 m"**: the point is outside the 29 communes, or in an area with no address nearby. Type the address instead.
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

- **Recommended:** Actions → **Release** → **Run workflow**, enter a version such as `0.1.0` (tick *pre-release* for a beta). The workflow writes it into `manifest.json`, commits it, tags `v0.1.0`, creates the GitHub release with generated notes and attaches `data_angers.zip`, which HACS installs.
- Or create a release by hand on GitHub with a tag such as `v0.1.0`: the workflow then builds and attaches `data_angers.zip`.
