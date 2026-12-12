/*
 * Data Angers — air quality and pollen card.
 *
 * Shipped with the integration and loaded by Home Assistant. Finds the
 * entities of a Data Angers entry by itself (entity registry: platform and
 * translation key), so the only setting is the place (config entry).
 */

const CARD = "data-angers-air-card";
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
    title: "Qualité de l'air et pollen",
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
    no_entities:
      "Aucun capteur Qualité de l'air ou Pollen pour ce lieu : activez les modules dans Configurer.",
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
    entry: "Lieu",
    show_tomorrow: "Afficher demain",
    show_pollinarium: "Afficher le pollinarium",
  },
  en: {
    title: "Air quality and pollen",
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
    no_entities:
      "No Air quality or Pollen sensor for this place: enable the modules in Configure.",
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

class DataAngersAirCard extends HTMLElement {
  setConfig(config) {
    this._config = { show_tomorrow: true, show_pollinarium: true, ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  static getStubConfig(hass) {
    return { entry: firstEntry(hass) };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entry", required: true, selector: { config_entry: { integration: DOMAIN } } },
        { name: "title", selector: { text: {} } },
        { name: "show_tomorrow", selector: { boolean: {} } },
        { name: "show_pollinarium", selector: { boolean: {} } },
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
    const title = config.title ?? text(hass, "title");

    let body;
    if (!config.entry) {
      body = `<div class="empty">${escape(text(hass, "no_entry"))}</div>`;
    } else if (!e.air_quality && !e.pollen_index && !e.pollen_emitting && !e.pollution_episode) {
      body = `<div class="empty">${escape(text(hass, "no_entities"))}</div>`;
    } else {
      body = this._air(e) + this._pollen(e);
    }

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

  _air(e) {
    const hass = this._hass;
    if (!e.air_quality && !e.pollution_episode) return "";
    const tomorrow = this._config.show_tomorrow ? badge(hass, e.air_quality_tomorrow, text(hass, "tomorrow")) : "";
    const updated = e.air_quality && e.air_quality.attributes.updated;
    return `
      <section>
        <h2>${escape(text(hass, "air"))}</h2>
        ${this._alert(e.pollution_episode, text(hass, "episode"))}
        ${this._config.show_tomorrow ? this._alert(e.pollution_episode_tomorrow, text(hass, "episode_tomorrow")) : ""}
        <div class="badges">${badge(hass, e.air_quality, text(hass, "today"))}${tomorrow}</div>
        ${POLLUTANTS.map((p) => row(hass, text(hass, p), e[`air_quality_${p}`])).join("")}
        ${updated ? `<div class="updated">${escape(text(hass, "updated"))} ${escape(formatDate(hass, updated))}</div>` : ""}
      </section>`;
  }

  _pollen(e) {
    const hass = this._hass;
    if (!e.pollen_index && !e.pollen_emitting) return "";
    let index = "";
    if (e.pollen_index) {
      const tomorrow = this._config.show_tomorrow ? badge(hass, e.pollen_index_tomorrow, text(hass, "tomorrow")) : "";
      index = `
        ${this._alert(e.pollen_alert, text(hass, "pollen_alert"))}
        <div class="badges">${badge(hass, e.pollen_index, text(hass, "today"))}${tomorrow}</div>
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
    const updated = e.pollen_index && e.pollen_index.attributes.updated;
    return `
      <section>
        <h2>${escape(text(hass, "pollen"))}</h2>
        ${index}
        ${pollinarium}
        ${updated ? `<div class="updated">${escape(text(hass, "updated"))} ${escape(formatDate(hass, updated))}</div>` : ""}
      </section>`;
  }
}

const STYLE = `
  .content { padding: 0 16px 16px; }
  .content.no-header { padding-top: 16px; }
  section + section { margin-top: 16px; border-top: 1px solid var(--divider-color); padding-top: 8px; }
  h2 { font-size: 1.05em; font-weight: 500; margin: 8px 0; }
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
`;

if (!customElements.get(CARD)) {
  customElements.define(CARD, DataAngersAirCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD,
    name: "Data Angers — air & pollen",
    description: "Air quality, pollution episodes and pollen of a Data Angers place.",
    preview: true,
    documentationURL: "https://github.com/lunarok/ha-data-angers",
  });
}
