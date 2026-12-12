/*
 * Data Angers — dashboard cards, one per type of device.
 *
 * Shipped with the integration and loaded by Home Assistant. Each card finds
 * the entities of its device in a Data Angers place by itself (entity
 * registry: platform and translation key), so the only setting is the place
 * (config entry).
 */

const DOMAIN = "data_angers";

// Official colours of the ATMO index and of the pollen index (1 to 6),
// and 7 (event) for air quality.
const COLORS = {
  1: "#50f0e6",
  2: "#50ccaa",
  3: "#f0e641",
  4: "#ff5050",
  5: "#960032",
  6: "#872181",
  7: "#888888",
};

const POLLUTANTS = ["pm25", "pm10", "o3", "no2", "so2"];
const TAXA = ["alder", "birch", "grass", "mugwort", "ragweed", "olive"];

const TEXT = {
  fr: {
    air: "Qualité de l'air",
    pollen: "Pollen",
    today: "Aujourd'hui",
    tomorrow: "Demain",
    episode: "Épisode de pollution",
    episode_tomorrow: "Épisode de pollution demain",
    pollen_alert: "Alerte pollen",
    emitting: "En émission au pollinarium",
    none_emitting: "Aucune espèce en émission au pollinarium",
    updated: "Mis à jour",
    no_entry: "Choisissez un lieu Data Angers dans l'éditeur de la carte.",
    no_entities: "Aucun capteur de ce type pour ce lieu : ajoutez l'équipement avec Ajouter un équipement.",
    pm25: "PM2,5",
    pm10: "PM10",
    o3: "O₃",
    no2: "NO₂",
    so2: "SO₂",
    alder: "Aulne",
    birch: "Bouleau",
    grass: "Graminées",
    mugwort: "Armoise",
    ragweed: "Ambroisie",
    olive: "Olivier",
    waste: "Déchets",
    household: "Ordures ménagères",
    recycling: "Tri sélectif",
    in_days: "Dans {n} jours",
    shifted: "Collecte décalée",
    then: "Puis",
    open: "Ouverte",
    closed: "Fermée",
    closes_at: "Ferme à {when}",
    opens_at: "Ouvre {when}",
    hours_today: "Aujourd'hui",
    closed_today: "Fermée aujourd'hui",
    show_recycling_centre: "Afficher la déchèterie",
    entry: "Lieu",
    show_tomorrow: "Afficher demain",
    show_pollinarium: "Afficher le pollinarium",
  },
  en: {
    air: "Air quality",
    pollen: "Pollen",
    today: "Today",
    tomorrow: "Tomorrow",
    episode: "Pollution episode",
    episode_tomorrow: "Pollution episode tomorrow",
    pollen_alert: "Pollen alert",
    emitting: "Emitting at the pollinarium",
    none_emitting: "No species emitting at the pollinarium",
    updated: "Updated",
    no_entry: "Choose a Data Angers place in the card editor.",
    no_entities: "No sensor of this kind for this place: add the device with Add device.",
    pm25: "PM2.5",
    pm10: "PM10",
    o3: "O₃",
    no2: "NO₂",
    so2: "SO₂",
    alder: "Alder",
    birch: "Birch",
    grass: "Grass",
    mugwort: "Mugwort",
    ragweed: "Ragweed",
    olive: "Olive",
    waste: "Waste",
    household: "Household waste",
    recycling: "Recycling",
    in_days: "In {n} days",
    shifted: "Collection moved",
    then: "Then",
    open: "Open",
    closed: "Closed",
    closes_at: "Closes {when}",
    opens_at: "Opens {when}",
    hours_today: "Today",
    closed_today: "Closed today",
    show_recycling_centre: "Show the recycling centre",
    entry: "Place",
    show_tomorrow: "Show tomorrow",
    show_pollinarium: "Show the pollinarium",
  },
};

function text(hass, key) {
  const language = (hass && hass.locale && hass.locale.language) || "en";
  const strings = language.startsWith("fr") ? TEXT.fr : TEXT.en;
  return strings[key] || TEXT.en[key] || key;
}

function escape(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
}

// Entities of a config entry, by translation key.
function entitiesOf(hass, entryId) {
  const found = {};
  if (!hass || !entryId) return found;
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN || !entity.translation_key) continue;
    const device = hass.devices && hass.devices[entity.device_id];
    if (!device || !(device.config_entries || []).includes(entryId)) continue;
    const state = hass.states[entity.entity_id];
    if (state) found[entity.translation_key] = state;
  }
  return found;
}

// Entities of a config entry as [translation key, state], all of them
// (several waste categories may share the "other" key).
function entityListOf(hass, entryId) {
  const found = [];
  if (!hass || !entryId) return found;
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN || !entity.translation_key) continue;
    const device = hass.devices && hass.devices[entity.device_id];
    if (!device || !(device.config_entries || []).includes(entryId)) continue;
    const state = hass.states[entity.entity_id];
    if (state) found.push([entity.translation_key, state]);
  }
  return found;
}

function localDay(hass, iso) {
  // A date sensor holds "YYYY-MM-DD": compare it with today's date there.
  const timeZone = (hass.config && hass.config.time_zone) || undefined;
  const today = new Date().toLocaleDateString("sv-SE", timeZone ? { timeZone } : {});
  const days = Math.round((Date.parse(iso) - Date.parse(today)) / 86400000);
  return Number.isNaN(days) ? undefined : days;
}

// Time of the next opening or closing: "18:00" today, else "lundi 09:00".
function formatChange(hass, iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const language = (hass.locale && hass.locale.language) || "en";
  const timeZone = (hass.config && hass.config.time_zone) || undefined;
  const zone = timeZone ? { timeZone } : {};
  const sameDay =
    date.toLocaleDateString("sv-SE", zone) === new Date().toLocaleDateString("sv-SE", zone);
  return date.toLocaleString(language, {
    ...zone,
    ...(sameDay ? {} : { weekday: "long" }),
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatDay(hass, iso, long = true) {
  const language = (hass.locale && hass.locale.language) || "en";
  const date = new Date(`${iso}T12:00:00Z`);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(language, {
    weekday: long ? "long" : "short",
    day: "numeric",
    month: long ? "long" : "short",
    timeZone: "UTC",
  });
}

// Device of the first entity found: its name is the default title.
function deviceName(hass, states) {
  for (const state of states) {
    const entity = state && hass.entities[state.entity_id];
    const device = entity && hass.devices && hass.devices[entity.device_id];
    if (device) return device.name_by_user || device.name;
  }
  return undefined;
}

function firstEntry(hass) {
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN) continue;
    const device = hass.devices && hass.devices[entity.device_id];
    if (device && device.config_entries && device.config_entries.length) {
      return device.config_entries[0];
    }
  }
  return undefined;
}

function formatState(hass, state) {
  if (!state) return "";
  return hass.formatEntityState ? hass.formatEntityState(state) : state.state;
}

function value(state) {
  const number = Number(state && state.attributes && state.attributes.value);
  return Number.isInteger(number) && number > 0 ? number : 0;
}

function bar(level, max = 6) {
  const cells = [];
  for (let i = 1; i <= max; i++) {
    const on = level >= i;
    cells.push(
      `<span class="cell" style="background:${on ? COLORS[Math.min(level, 7)] : "var(--divider-color)"}"></span>`,
    );
  }
  return `<span class="bar" aria-hidden="true">${cells.join("")}</span>`;
}

function badge(hass, state, label) {
  if (!state) return "";
  const level = value(state);
  const color = (state.attributes && state.attributes.color) || COLORS[level] || "var(--disabled-color)";
  const dark = level >= 4;
  return `
    <div class="badge" style="background:${escape(color)};color:${dark ? "#fff" : "#000"}">
      <span class="when">${escape(label)}</span>
      <span class="level">${escape(formatState(hass, state))}</span>
    </div>`;
}

function row(hass, label, state, extra = "") {
  if (!state) return "";
  const unavailable = ["unavailable", "unknown"].includes(state.state);
  return `
    <div class="row">
      <span class="name">${escape(label)}</span>
      ${bar(unavailable ? 0 : value(state))}
      <span class="value">${escape(formatState(hass, state))}${extra}</span>
    </div>`;
}

function formatDate(hass, iso) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const language = (hass.locale && hass.locale.language) || "en";
  const withTime = String(iso).includes("T");
  const timeZone = hass.config && hass.config.time_zone;
  return date.toLocaleString(language, {
    ...(timeZone ? { timeZone } : {}),
    day: "numeric",
    month: "short",
    ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}),
  });
}

// Base of the cards: settings, rendering, visual editor.
class DataAngersCard extends HTMLElement {
  setConfig(config) {
    this._config = { show_tomorrow: true, ...this.constructor.defaults, ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  static defaults = {};

  static tomorrowOption = true;

  // Extra settings of the card, after the place, the title and "tomorrow".
  static extraSchema = [];

  static getStubConfig(hass) {
    return { entry: firstEntry(hass) };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entry", required: true, selector: { config_entry: { integration: DOMAIN } } },
        { name: "title", selector: { text: {} } },
        ...(this.tomorrowOption ? [{ name: "show_tomorrow", selector: { boolean: {} } }] : []),
        ...this.extraSchema,
      ],
      computeLabel: (schema, hass) => {
        if (schema.name === "title") return hass.localize("ui.panel.lovelace.editor.card.generic.title");
        return text(hass, schema.name);
      },
    };
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const config = this._config;
    const e = entitiesOf(hass, config.entry);
    const main = this._main(e);
    let body;
    if (!config.entry) {
      body = `<div class="empty">${escape(text(hass, "no_entry"))}</div>`;
    } else if (!main.length) {
      body = `<div class="empty">${escape(text(hass, "no_entities"))}</div>`;
    } else {
      body = this._body(e);
    }
    const title = config.title ?? deviceName(hass, main) ?? text(hass, this.constructor.titleKey);
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card${title ? ` header="${escape(title)}"` : ""}>
        <div class="content${title ? "" : " no-header"}">${body}</div>
      </ha-card>`;
  }

  _alert(state, label) {
    if (!state || state.state !== "on") return "";
    const pollutants = (state.attributes.pollutants || [])
      .map((p) => text(this._hass, p))
      .join(", ");
    const level =
      state.attributes.level && this._hass.formatEntityAttributeValue
        ? this._hass.formatEntityAttributeValue(state, "level")
        : "";
    return `
      <div class="alert">
        <ha-icon icon="mdi:alert"></ha-icon>
        <span>${escape(label)}${level ? ` : ${escape(level)}` : ""}${pollutants ? ` (${escape(pollutants)})` : ""}</span>
      </div>`;
  }

  _badges(today, tomorrow) {
    const hass = this._hass;
    const second = this._config.show_tomorrow ? badge(hass, tomorrow, text(hass, "tomorrow")) : "";
    return `<div class="badges">${badge(hass, today, text(hass, "today"))}${second}</div>`;
  }

  _updated(iso) {
    const hass = this._hass;
    return iso ? `<div class="updated">${escape(text(hass, "updated"))} ${escape(formatDate(hass, iso))}</div>` : "";
  }
}

// Air quality device: index, pollutants, pollution episodes.
class DataAngersAirCard extends DataAngersCard {
  static titleKey = "air";

  _main(e) {
    return [e.air_quality, e.pollution_episode].filter(Boolean);
  }

  _body(e) {
    const hass = this._hass;
    return `
      ${this._alert(e.pollution_episode, text(hass, "episode"))}
      ${this._config.show_tomorrow ? this._alert(e.pollution_episode_tomorrow, text(hass, "episode_tomorrow")) : ""}
      ${e.air_quality ? this._badges(e.air_quality, e.air_quality_tomorrow) : ""}
      ${POLLUTANTS.map((p) => row(hass, text(hass, p), e[`air_quality_${p}`])).join("")}
      ${this._updated(e.air_quality && e.air_quality.attributes.updated)}`;
  }
}

// Pollen device: index, taxa with concentration, alert, pollinarium.
class DataAngersPollenCard extends DataAngersCard {
  static titleKey = "pollen";

  static defaults = { show_pollinarium: true };

  static extraSchema = [{ name: "show_pollinarium", selector: { boolean: {} } }];

  _main(e) {
    return [e.pollen_index, e.pollen_emitting].filter(Boolean);
  }

  _body(e) {
    const hass = this._hass;
    let index = "";
    if (e.pollen_index) {
      index = `
        ${this._alert(e.pollen_alert, text(hass, "pollen_alert"))}
        ${this._badges(e.pollen_index, e.pollen_index_tomorrow)}
        ${TAXA.map((t) => {
          const conc = e[`pollen_concentration_${t}`];
          const extra =
            conc && !["unavailable", "unknown"].includes(conc.state)
              ? ` <span class="conc">${escape(formatState(hass, conc))}</span>`
              : "";
          return row(hass, text(hass, t), e[`pollen_index_${t}`], extra);
        }).join("")}`;
    }
    let pollinarium = "";
    if (this._config.show_pollinarium && e.pollen_emitting) {
      const species = e.pollen_emitting.attributes.species || [];
      pollinarium = species.length
        ? `<div class="pollinarium"><ha-icon icon="mdi:flower-pollen"></ha-icon><span>${escape(text(hass, "emitting"))} : ${escape(species.join(", "))}</span></div>`
        : `<div class="pollinarium muted"><ha-icon icon="mdi:flower-pollen-outline"></ha-icon><span>${escape(text(hass, "none_emitting"))}</span></div>`;
    }
    return `${index}${pollinarium}${this._updated(e.pollen_index && e.pollen_index.attributes.updated)}`;
  }
}


// Colours of the bins of Angers Loire Métropole.
const BINS = {
  next_collection_household: { color: "#4f5b5e", icon: "mdi:trash-can-outline" },
  next_collection_recycling: { color: "#f2c200", icon: "mdi:recycle" },
  next_collection_other: { color: "#7a8a8c", icon: "mdi:delete-empty-outline" },
};

// Waste device: next collection of each category, recycling centre.
class DataAngersWasteCard extends DataAngersCard {
  static titleKey = "waste";

  static tomorrowOption = false;

  static defaults = { show_recycling_centre: true };

  static extraSchema = [{ name: "show_recycling_centre", selector: { boolean: {} } }];

  _collections() {
    return entityListOf(this._hass, this._config.entry)
      .filter(([key]) => key.startsWith("next_collection_"))
      .sort((a, b) => String(a[1].state).localeCompare(String(b[1].state)));
  }

  _main(e) {
    return [...this._collections().map(([, state]) => state), e.recycling_centre_open].filter(Boolean);
  }

  _name(key, state) {
    if (key === "next_collection_household" || key === "next_collection_recycling") {
      return text(this._hass, key.replace("next_collection_", ""));
    }
    return state.attributes.friendly_name || key;
  }

  _when(days, iso) {
    const hass = this._hass;
    if (days === 0) return text(hass, "today");
    if (days === 1) return text(hass, "tomorrow");
    if (days !== undefined && days < 7) return formatDay(hass, iso);
    return days !== undefined ? text(hass, "in_days").replace("{n}", days) : "";
  }

  _collection(key, state) {
    const hass = this._hass;
    const bin = BINS[key] || BINS.next_collection_other;
    const iso = state.state;
    const known = /^\d{4}-\d{2}-\d{2}$/.test(iso);
    const days = known ? localDay(hass, iso) : undefined;
    const soon = days === 0 || days === 1;
    const later = (state.attributes.next_dates || []).slice(1, 3).map((d) => formatDay(hass, d, false));
    const shifted = state.attributes.exception ? `<span class="tag">${escape(text(hass, "shifted"))}</span>` : "";
    return `
      <div class="bin${soon ? " soon" : ""}" style="--bin:${bin.color}">
        <span class="bin-icon"><ha-icon icon="${bin.icon}"></ha-icon></span>
        <div class="bin-text">
          <div class="bin-name">${escape(this._name(key, state))}</div>
          <div class="bin-when">${known ? escape(this._when(days, iso)) : escape(formatState(hass, state))}
            ${known && days !== undefined && days >= 7 ? `<span class="muted">· ${escape(formatDay(hass, iso, false))}</span>` : ""}
            ${shifted}</div>
          ${later.length ? `<div class="bin-next muted">${escape(text(hass, "then"))} ${escape(later.join(", "))}</div>` : ""}
        </div>
      </div>`;
  }

  _centre(open, change) {
    const hass = this._hass;
    if (!open || ["unavailable", "unknown"].includes(open.state)) return "";
    const isOpen = open.state === "on";
    const a = open.attributes;
    let next = "";
    if (change && !["unavailable", "unknown"].includes(change.state)) {
      const when = formatChange(hass, change.state);
      next = text(hass, isOpen ? "closes_at" : "opens_at").replace("{when}", when);
    }
    const hours = a.today && a.today.length
      ? `${text(hass, "hours_today")} : ${a.today.join(", ")}`
      : text(hass, "closed_today");
    return `
      <div class="centre">
        <ha-icon icon="mdi:warehouse"></ha-icon>
        <div class="bin-text">
          <div class="bin-name">${escape(a.name || "")}
            <span class="tag ${isOpen ? "open" : "closed"}">${escape(text(hass, isOpen ? "open" : "closed"))}</span></div>
          <div class="muted">${escape(next)}${next ? " · " : ""}${escape(hours)}</div>
        </div>
      </div>`;
  }

  _body(e) {
    const collections = this._collections().map(([key, state]) => this._collection(key, state)).join("");
    const centre = this._config.show_recycling_centre
      ? this._centre(e.recycling_centre_open, e.recycling_centre_next_change)
      : "";
    return `${collections}${centre}`;
  }
}

const STYLE = `
  .content { padding: 0 16px 16px; }
  .content.no-header { padding-top: 16px; }
  .badges { display: flex; gap: 8px; margin-bottom: 8px; }
  .badge { flex: 1; border-radius: 10px; padding: 8px 12px; display: flex; flex-direction: column; }
  .badge .when { font-size: 0.8em; opacity: 0.8; }
  .badge .level { font-size: 1.15em; font-weight: 500; }
  .row { display: grid; grid-template-columns: 6.5em auto 1fr; align-items: center; gap: 10px; padding: 3px 0; }
  .row .name { color: var(--primary-text-color); }
  .row .value { color: var(--secondary-text-color); font-size: 0.9em; }
  .conc { opacity: 0.8; }
  .bar { display: inline-flex; gap: 2px; }
  .cell { width: 14px; height: 8px; border-radius: 2px; display: inline-block; }
  .alert { display: flex; align-items: center; gap: 8px; padding: 8px 12px; margin-bottom: 8px;
    border-radius: 10px; background: rgba(var(--rgb-error-color, 219, 68, 55), 0.15); color: var(--error-color); }
  .pollinarium { display: flex; align-items: center; gap: 8px; margin-top: 8px; }
  .muted { color: var(--secondary-text-color); }
  .updated { margin-top: 8px; font-size: 0.8em; color: var(--secondary-text-color); }
  .empty { color: var(--secondary-text-color); }
  ha-icon { --mdc-icon-size: 20px; }
  .bin, .centre { display: flex; align-items: flex-start; gap: 12px; padding: 8px 0; }
  .bin + .bin, .centre { border-top: 1px solid var(--divider-color); }
  .bin-icon { width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center;
    justify-content: center; background: var(--bin); color: #fff; flex: none; }
  .bin.soon .bin-when { color: var(--primary-color); font-weight: 500; }
  .bin-name { font-weight: 500; }
  .bin-next { font-size: 0.85em; }
  .centre ha-icon { width: 36px; text-align: center; color: var(--secondary-text-color); }
  .tag { font-size: 0.75em; padding: 1px 6px; border-radius: 8px; margin-left: 6px;
    background: var(--secondary-background-color, #eee); color: var(--secondary-text-color); font-weight: 400; }
  .tag.open { background: rgba(67, 160, 71, 0.15); color: #2e7d32; }
  .tag.closed { background: rgba(219, 68, 55, 0.12); color: var(--error-color); }
`;

const CARDS = [
  {
    type: "data-angers-waste-card",
    element: DataAngersWasteCard,
    name: "Data Angers — Waste",
    description: "Next collections and recycling centre of a Data Angers place.",
  },
  {
    type: "data-angers-air-card",
    element: DataAngersAirCard,
    name: "Data Angers — Air quality",
    description: "Air quality index, pollutants and pollution episodes of a Data Angers place.",
  },
  {
    type: "data-angers-pollen-card",
    element: DataAngersPollenCard,
    name: "Data Angers — Pollen",
    description: "Pollen index, pollen levels and concentrations, pollinarium of a Data Angers place.",
  },
];

window.customCards = window.customCards || [];
for (const card of CARDS) {
  if (customElements.get(card.type)) continue;
  customElements.define(card.type, card.element);
  window.customCards.push({
    type: card.type,
    name: card.name,
    description: card.description,
    preview: true,
    documentationURL: "https://github.com/lunarok/ha-data-angers",
  });
}
