/*
 * Data Angers — dashboard cards, one per type of device.
 *
 * Shipped with the integration and loaded by Home Assistant. Each card finds
 * the entities of its device in a Data Angers place by itself (entity
 * registry: platform and translation key), so the only setting is the place
 * (config entry), the stop (device) for the Irigo card, or the car parks.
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
    irigo: "Irigo",
    device: "Arrêt",
    no_stop: "Choisissez un arrêt Irigo dans l'éditeur de la carte.",
    no_departure: "Aucun passage prévu.",
    now: "À l'approche",
    minutes: "{n} min",
    delay: "+{n} min",
    early: "{n} min d'avance",
    realtime: "Temps réel",
    scheduled_only: "Horaire théorique",
    by_line: "Regrouper par ligne et direction",
    count: "Nombre de passages (3 au plus par ligne)",
    show_disruption: "Afficher les perturbations",
    disruption: "Perturbation",
    more_info: "Plan de déviation",
    until: "jusqu'au {when}",
    parkings: "Parkings",
    devices: "Parkings",
    no_parking: "Choisissez un ou plusieurs parkings dans l'éditeur de la carte.",
    spaces: "places",
    full: "Complet",
    of_capacity: "sur {n}",
    show_capacity: "Afficher la capacité et le taux d'occupation",
    works: "Travaux",
    works_device: "Équipement Travaux",
    no_works_device: "Choisissez un équipement Travaux dans l'éditeur de la carte.",
    no_works: "Aucun chantier en cours.",
    works_in_progress: "En cours",
    works_upcoming: "Dans les 7 jours",
    show_upcoming: "Afficher les travaux des 7 prochains jours",
    limit: "Nombre de chantiers affichés par liste",
    from: "à partir du {when}",
    traffic_normal: "Circulation normale",
    traffic_slow: "Circulation ralentie",
    traffic_deviated: "Circulation interdite ou déviée",
    tram: "Tram",
    event: "Événement",
    more: "et {n} autres",
    dropoff: "Points d'apport",
    dropoff_glass: "Verre",
    dropoff_recycling: "Emballages et papiers",
    dropoff_household: "Ordures ménagères",
    dropoff_biowaste: "Biodéchets",
    dropoff_textile: "Textile",
    show_search: "Afficher la recherche « Où jeter ? »",
    where_to_dispose: "Où jeter ?",
    search_placeholder: "Un déchet : bouteille, pile, carton pizza…",
    no_result: "Aucun déchet trouvé. Essayez un autre mot.",
    search_error: "La recherche n'a pas abouti.",
    nearest: "Au plus près : {where}",
    dest_recycling: "Bac ou borne de tri",
    dest_glass: "Borne à verre",
    dest_biowaste: "Borne à biodéchets",
    dest_compost: "Composteur",
    dest_household: "Ordures ménagères",
    dest_recycling_centre: "Déchèterie",
    dest_shops: "Magasins de la grande distribution",
    dest_associations: "Associations",
    dest_pharmacy: "Pharmacie",
    dest_optician: "Opticien",
    dest_firewood: "Bois de chauffage",
    dest_garage: "Garagiste",
    dest_specialist: "Entreprise spécialisée (sur rendez-vous)",
    dest_textile: "Borne textile",
    centre_named: "Déchèterie : {name}",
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
    irigo: "Irigo",
    device: "Stop",
    no_stop: "Choose an Irigo stop in the card editor.",
    no_departure: "No departure planned.",
    now: "Approaching",
    minutes: "{n} min",
    delay: "+{n} min",
    early: "{n} min early",
    realtime: "Real time",
    scheduled_only: "Timetable",
    by_line: "Group by line and direction",
    count: "Number of departures (3 at most per line)",
    show_disruption: "Show disruptions",
    disruption: "Disruption",
    more_info: "Detour map",
    until: "until {when}",
    parkings: "Car parks",
    devices: "Car parks",
    no_parking: "Choose one or more car parks in the card editor.",
    spaces: "spaces",
    full: "Full",
    of_capacity: "of {n}",
    show_capacity: "Show capacity and occupancy",
    works: "Roadworks",
    works_device: "Roadworks device",
    no_works_device: "Choose a Roadworks device in the card editor.",
    no_works: "No works in progress.",
    works_in_progress: "In progress",
    works_upcoming: "Within 7 days",
    show_upcoming: "Show the works of the next 7 days",
    limit: "Number of works shown per list",
    from: "from {when}",
    traffic_normal: "Normal traffic",
    traffic_slow: "Slow traffic",
    traffic_deviated: "Road closed or diverted",
    tram: "Tram",
    event: "Event",
    more: "and {n} more",
    dropoff: "Drop-off points",
    dropoff_glass: "Glass",
    dropoff_recycling: "Packaging and paper",
    dropoff_household: "Household waste",
    dropoff_biowaste: "Food waste",
    dropoff_textile: "Textile",
    show_search: "Show the \"Where to dispose of it?\" search",
    where_to_dispose: "Where to dispose of it?",
    search_placeholder: "A waste, in French: bouteille, pile, carton pizza…",
    no_result: "No waste found. Try another word.",
    search_error: "The search failed.",
    nearest: "Closest: {where}",
    dest_recycling: "Recycling bin",
    dest_glass: "Glass bin",
    dest_biowaste: "Food waste bin",
    dest_compost: "Compost",
    dest_household: "Household waste",
    dest_recycling_centre: "Recycling centre",
    dest_shops: "Supermarkets",
    dest_associations: "Charities",
    dest_pharmacy: "Pharmacy",
    dest_optician: "Optician",
    dest_firewood: "Firewood",
    dest_garage: "Garage",
    dest_specialist: "Specialist company (by appointment)",
    dest_textile: "Textile bin",
    centre_named: "Recycling centre: {name}",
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

// Entities of a device as [translation key, state].
function deviceEntities(hass, deviceId) {
  const found = [];
  if (!hass || !deviceId) return found;
  for (const entity of Object.values(hass.entities || {})) {
    if (entity.platform !== DOMAIN || entity.device_id !== deviceId) continue;
    const state = hass.states[entity.entity_id];
    if (state && entity.translation_key) found.push([entity.translation_key, state]);
  }
  return found;
}

// Irigo stop devices: the ones holding a "next departure" sensor.
function irigoStops(hass) {
  const stops = [];
  for (const entity of Object.values((hass && hass.entities) || {})) {
    if (entity.platform === DOMAIN && entity.translation_key === "next_departure" && entity.device_id) {
      stops.push(entity.device_id);
    }
  }
  return stops;
}

// Irigo stop device: next departures by line or in order, disruptions.
class DataAngersIrigoCard extends DataAngersCard {
  static titleKey = "irigo";

  static defaults = { by_line: true, count: 6, show_disruption: true };

  static getStubConfig(hass) {
    return { device: irigoStops(hass)[0] };
  }

  static getConfigForm() {
    return {
      schema: [
        {
          name: "device",
          required: true,
          selector: { device: { integration: DOMAIN, manufacturer: "Irigo" } },
        },
        { name: "title", selector: { text: {} } },
        { name: "by_line", selector: { boolean: {} } },
        { name: "count", selector: { number: { min: 1, max: 10, mode: "box" } } },
        { name: "show_disruption", selector: { boolean: {} } },
      ],
      computeLabel: (schema, hass) => {
        if (schema.name === "title") return hass.localize("ui.panel.lovelace.editor.card.generic.title");
        return text(hass, schema.name);
      },
    };
  }

  connectedCallback() {
    // Minutes go down even when no sensor changes.
    this._timer = setInterval(() => this._render(), 30000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  getCardSize() {
    return 4;
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const config = this._config;
    const list = deviceEntities(hass, config.device);
    const stop = (list.find(([key]) => key === "next_departure") || [])[1];
    const lines = list.filter(([key]) => key === "line_departure").map(([, state]) => state);
    const disruption = (list.find(([key]) => key === "disruption") || [])[1];
    let body;
    if (!config.device) {
      body = `<div class="empty">${escape(text(hass, "no_stop"))}</div>`;
    } else if (!stop) {
      body = `<div class="empty">${escape(text(hass, "no_entities"))}</div>`;
    } else {
      const departures = config.by_line ? this._lines(lines) : this._departures(stop, lines);
      body = `${config.show_disruption ? this._disruptions(disruption) : ""}${departures}${this._feed(stop)}`;
    }
    const title = config.title ?? deviceName(hass, [stop]) ?? text(hass, "irigo");
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card${title ? ` header="${escape(title)}"` : ""}>
        <div class="content${title ? "" : " no-header"}">${body}</div>
      </ha-card>`;
  }

  // "3 min" within the hour, else the time; delay or advance in real time.
  _time(departure) {
    const hass = this._hass;
    const when = new Date(departure.time);
    if (Number.isNaN(when.getTime())) return "";
    const minutes = Math.floor((when.getTime() - Date.now()) / 60000);
    let label;
    if (minutes < 1) label = text(hass, "now");
    else if (minutes < 60) label = text(hass, "minutes").replace("{n}", minutes);
    else label = formatChange(hass, departure.time);
    const live = departure.realtime
      ? `<ha-icon class="live" icon="mdi:access-point" title="${escape(text(hass, "realtime"))}"></ha-icon>`
      : "";
    let delay = "";
    if (departure.realtime && departure.delay > 0) {
      delay = ` <span class="late">${escape(text(hass, "delay").replace("{n}", departure.delay))}</span>`;
    } else if (departure.realtime && departure.delay < 0) {
      delay = ` <span class="muted">${escape(text(hass, "early").replace("{n}", -departure.delay))}</span>`;
    }
    return `<span class="time${departure.realtime ? " realtime" : ""}">${live}${escape(label)}</span>${delay}`;
  }

  _badge(name, color, textColor) {
    const background = color ? `#${String(color).replace("#", "")}` : "var(--primary-color)";
    const foreground = textColor ? `#${String(textColor).replace("#", "")}` : "#fff";
    return `<span class="line" style="background:${escape(background)};color:${escape(foreground)}">${escape(name)}</span>`;
  }

  // One row per line and direction: its next departures.
  _lines(lines) {
    const hass = this._hass;
    const rows = lines
      .filter((state) => (state.attributes.departures || []).length)
      .sort((a, b) => String(a.state).localeCompare(String(b.state)))
      .map((state) => {
        const a = state.attributes;
        const times = (a.departures || [])
          .slice(0, Math.min(this._config.count, 3))
          .map((d) => `<span class="slot">${this._time(d)}</span>`)
          .join("");
        return `
          <div class="departure by-line">
            ${this._badge(a.line, a.line_color, a.line_text_color)}
            <div class="stack">
              <span class="destination">${escape(a.destination || "")}</span>
              <span class="times">${times}</span>
            </div>
          </div>`;
      });
    return rows.length ? rows.join("") : `<div class="empty">${escape(text(hass, "no_departure"))}</div>`;
  }

  // All followed lines together, in order.
  _departures(stop, lines) {
    const hass = this._hass;
    const colors = {};
    for (const state of lines) {
      colors[state.attributes.line] = [state.attributes.line_color, state.attributes.line_text_color];
    }
    const rows = (stop.attributes.departures || []).slice(0, this._config.count).map((d) => {
      const [color, textColor] = colors[d.line] || [];
      return `
        <div class="departure">
          ${this._badge(d.line, color, textColor)}
          <span class="destination">${escape(d.destination || "")}</span>
          <span class="times"><span class="slot">${this._time(d)}</span></span>
        </div>`;
    });
    return rows.length ? rows.join("") : `<div class="empty">${escape(text(hass, "no_departure"))}</div>`;
  }

  _disruptions(state) {
    const hass = this._hass;
    if (!state || state.state !== "on") return "";
    return (state.attributes.alerts || [])
      .map((alert) => {
        const lines = (alert.lines || []).join(", ");
        const until = alert.end ? text(hass, "until").replace("{when}", formatDate(hass, alert.end)) : "";
        const link = alert.url
          ? ` <a href="${escape(alert.url)}" target="_blank" rel="noopener noreferrer">${escape(text(hass, "more_info"))}</a>`
          : "";
        return `
          <div class="alert">
            <ha-icon icon="mdi:alert"></ha-icon>
            <span><b>${escape(alert.title || text(hass, "disruption"))}</b>${lines ? ` (${escape(lines)})` : ""}${until ? ` · ${escape(until)}` : ""}${link}</span>
          </div>`;
      })
      .join("");
  }

  _feed(stop) {
    const hass = this._hass;
    const live = stop.attributes.realtime_feed;
    return `<div class="updated">${escape(text(hass, live ? "realtime" : "scheduled_only"))}</div>`;
  }
}

// Car park devices: the ones holding a "free spaces" sensor.
function parkingDevices(hass) {
  const found = [];
  for (const entity of Object.values((hass && hass.entities) || {})) {
    if (entity.platform === DOMAIN && entity.translation_key === "parking_free" && entity.device_id) {
      found.push(entity.device_id);
    }
  }
  return found;
}

// Car parks: free spaces, occupancy bar, full.
class DataAngersParkingCard extends DataAngersCard {
  static titleKey = "parkings";

  static defaults = { show_capacity: true };

  static getStubConfig(hass) {
    return { devices: parkingDevices(hass).slice(0, 3) };
  }

  static getConfigForm() {
    return {
      schema: [
        {
          name: "devices",
          required: true,
          selector: { device: { integration: DOMAIN, manufacturer: "ALTER", multiple: true } },
        },
        { name: "title", selector: { text: {} } },
        { name: "show_capacity", selector: { boolean: {} } },
      ],
      computeLabel: (schema, hass) => {
        if (schema.name === "title") return hass.localize("ui.panel.lovelace.editor.card.generic.title");
        return text(hass, schema.name);
      },
    };
  }

  getCardSize() {
    return 1 + (this._config && this._config.devices ? this._config.devices.length : 1);
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const devices = [].concat(this._config.devices || []);
    let body;
    if (!devices.length) {
      body = `<div class="empty">${escape(text(hass, "no_parking"))}</div>`;
    } else {
      const rows = devices.map((id) => this._park(id)).filter(Boolean);
      body = rows.length ? rows.join("") : `<div class="empty">${escape(text(hass, "no_entities"))}</div>`;
    }
    const title = this._config.title ?? text(hass, "parkings");
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card${title ? ` header="${escape(title)}"` : ""}>
        <div class="content${title ? "" : " no-header"}">${body}</div>
      </ha-card>`;
  }

  _park(deviceId) {
    const hass = this._hass;
    const list = deviceEntities(hass, deviceId);
    const free = (list.find(([key]) => key === "parking_free") || [])[1];
    if (!free) return "";
    const occupancy = (list.find(([key]) => key === "parking_occupancy") || [])[1];
    const full = (list.find(([key]) => key === "parking_full") || [])[1];
    const device = hass.devices && hass.devices[deviceId];
    const name = device ? device.name_by_user || device.name : free.attributes.parking;
    const unavailable = ["unavailable", "unknown"].includes(free.state);
    const isFull = full && full.state === "on";
    const percent = occupancy && !["unavailable", "unknown"].includes(occupancy.state) ? Number(occupancy.state) : undefined;
    const color = isFull || percent >= 90 ? "var(--error-color, #db4437)" : percent >= 70 ? "var(--warning-color, #e65100)" : "var(--success-color, #2e7d32)";
    const capacity = free.attributes.capacity;
    const details = this._config.show_capacity && percent !== undefined
      ? `<div class="gauge"><span style="width:${Math.min(100, Math.max(0, percent))}%;background:${color}"></span></div>
         <div class="muted small">${escape(text(hass, "of_capacity").replace("{n}", capacity))} · ${escape(formatState(hass, occupancy))}</div>`
      : "";
    return `
      <div class="park">
        <ha-icon icon="mdi:parking"></ha-icon>
        <div class="park-text">
          <div class="bin-name">${escape(name)}${isFull ? `<span class="tag closed">${escape(text(hass, "full"))}</span>` : ""}</div>
          ${details}
        </div>
        <div class="free" style="color:${unavailable ? "var(--disabled-color)" : color}">
          <span class="count">${unavailable ? "—" : escape(free.state)}</span>
          <span class="muted small">${escape(text(hass, "spaces"))}</span>
        </div>
      </div>`;
  }
}

// Roadworks devices: the ones holding a "works in progress" sensor.
function worksDevices(hass) {
  const found = [];
  for (const entity of Object.values((hass && hass.entities) || {})) {
    if (entity.platform === DOMAIN && entity.translation_key === "works_in_progress" && entity.device_id) {
      found.push(entity.device_id);
    }
  }
  return found;
}

const TRAFFIC = {
  normal: { icon: "mdi:traffic-cone", color: "var(--secondary-text-color)" },
  slow: { icon: "mdi:car-clock", color: "var(--warning-color, #e65100)" },
  deviated: { icon: "mdi:sign-direction-remove", color: "var(--error-color, #db4437)" },
};

// Roadworks: works in progress around the place or a zone, then upcoming.
class DataAngersWorksCard extends DataAngersCard {
  static titleKey = "works";

  static defaults = { show_upcoming: true, limit: 5 };

  static getStubConfig(hass) {
    return { device: worksDevices(hass)[0] };
  }

  static getConfigForm() {
    return {
      schema: [
        {
          name: "device",
          required: true,
          selector: { device: { integration: DOMAIN, manufacturer: "Ville d'Angers", model: "Info Travaux" } },
        },
        { name: "title", selector: { text: {} } },
        { name: "show_upcoming", selector: { boolean: {} } },
        { name: "limit", selector: { number: { min: 1, max: 20, mode: "box" } } },
      ],
      computeLabel: (schema, hass) => {
        if (schema.name === "title") return hass.localize("ui.panel.lovelace.editor.card.generic.title");
        if (schema.name === "device") return text(hass, "works_device");
        return text(hass, schema.name);
      },
    };
  }

  getCardSize() {
    return 2 + Number((this._config && this._config.limit) || 5);
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const config = this._config;
    const list = deviceEntities(hass, config.device);
    const current = (list.find(([key]) => key === "works_in_progress") || [])[1];
    const upcoming = (list.find(([key]) => key === "works_upcoming") || [])[1];
    let body;
    if (!config.device) {
      body = `<div class="empty">${escape(text(hass, "no_works_device"))}</div>`;
    } else if (!current || ["unavailable", "unknown"].includes(current.state)) {
      body = `<div class="empty">${escape(text(hass, "no_entities"))}</div>`;
    } else {
      const works = current.attributes.works || [];
      body = works.length
        ? this._list(works, false)
        : `<div class="empty">${escape(text(hass, "no_works"))}</div>`;
      const soon = (upcoming && upcoming.attributes.works) || [];
      if (config.show_upcoming && soon.length) {
        body += `<div class="section">${escape(text(hass, "works_upcoming"))}</div>${this._list(soon, true)}`;
      }
    }
    const title = config.title ?? deviceName(hass, [current]) ?? text(hass, "works");
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card${title ? ` header="${escape(title)}"` : ""}>
        <div class="content${title ? "" : " no-header"}">${body}</div>
      </ha-card>`;
  }

  _list(works, upcoming) {
    const hass = this._hass;
    const limit = Math.max(1, Number(this._config.limit) || 5);
    const rows = works.slice(0, limit).map((w) => this._work(w, upcoming));
    if (works.length > limit) {
      rows.push(`<div class="muted small more">${escape(text(hass, "more").replace("{n}", works.length - limit))}</div>`);
    }
    return rows.join("");
  }

  _work(w, upcoming) {
    const hass = this._hass;
    const traffic = TRAFFIC[w.traffic] || TRAFFIC.normal;
    const label = text(hass, { normal: "traffic_normal", slow: "traffic_slow", deviated: "traffic_deviated" }[w.traffic] || "traffic_normal");
    const when = upcoming
      ? text(hass, "from").replace("{when}", formatDate(hass, w.start))
      : w.end
        ? text(hass, "until").replace("{when}", formatDate(hass, w.end))
        : "";
    const distance = Number.isFinite(w.distance)
      ? w.distance >= 1000
        ? `${(w.distance / 1000).toLocaleString((hass.locale && hass.locale.language) || "en", { maximumFractionDigits: 1 })} km`
        : `${w.distance} m`
      : "";
    const tags = `${w.tramway ? `<span class="tag">${escape(text(hass, "tram"))}</span>` : ""}${w.event ? `<span class="tag">${escape(text(hass, "event"))}</span>` : ""}`;
    const details = [w.address, when, distance].filter(Boolean).map(escape).join(" · ");
    return `
      <div class="work">
        <ha-icon icon="${traffic.icon}" style="color:${traffic.color}" title="${escape(label)}"></ha-icon>
        <div class="park-text">
          <div class="bin-name">${escape(w.title)}${tags}</div>
          <div class="muted small">${escape(label)}${details ? ` · ${details}` : ""}</div>
        </div>
      </div>`;
  }
}

const DROPOFF = [
  ["glass", "mdi:bottle-wine", "#2e7d32"],
  ["recycling", "mdi:recycle", "#f9a825"],
  ["household", "mdi:trash-can", "#616161"],
  ["biowaste", "mdi:food-apple", "#8d6e63"],
  ["textile", "mdi:tshirt-crew", "#7b1fa2"],
];
const DROPOFF_LABELS = {
  glass: "dropoff_glass",
  recycling: "dropoff_recycling",
  household: "dropoff_household",
  biowaste: "dropoff_biowaste",
  textile: "dropoff_textile",
};

function formatDistance(hass, metres) {
  if (!Number.isFinite(metres)) return "";
  if (metres < 1000) return `${Math.round(metres)} m`;
  const language = (hass.locale && hass.locale.language) || "en";
  return `${(metres / 1000).toLocaleString(language, { maximumFractionDigits: 1 })} km`;
}

// Drop-off points of a place, and the "Où jeter ?" search.
class DataAngersDropoffCard extends DataAngersCard {
  static titleKey = "dropoff";

  static tomorrowOption = false;

  static defaults = { show_search: true };

  static extraSchema = [{ name: "show_search", selector: { boolean: {} } }];

  _main(e) {
    return DROPOFF.map(([kind]) => e[`dropoff_${kind}`]).filter(Boolean);
  }

  _render() {
    if (!this._config || !this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const config = this._config;
    const main = this._main(entitiesOf(hass, config.entry));
    const title = config.title ?? deviceName(hass, main) ?? text(hass, "dropoff");
    const key = `${title}|${config.show_search}|${hass.locale && hass.locale.language}`;
    if (this._shell !== key) {
      // Built once: typing in the search box must survive state updates.
      this._shell = key;
      this.shadowRoot.innerHTML = `
        <style>${STYLE}</style>
        <ha-card${title ? ` header="${escape(title)}"` : ""}>
          <div class="content${title ? "" : " no-header"}">
            <div class="points"></div>
            ${config.show_search ? `
              <div class="section">${escape(text(hass, "where_to_dispose"))}</div>
              <input class="search" type="search" placeholder="${escape(text(hass, "search_placeholder"))}">
              <div class="results"></div>` : ""}
          </div>
        </ha-card>`;
      const input = this.shadowRoot.querySelector(".search");
      if (input) {
        input.value = this._query || "";
        input.addEventListener("input", () => {
          clearTimeout(this._debounce);
          this._debounce = setTimeout(() => this._search(input.value), 400);
        });
      }
      this._showResults();
    }
    let body;
    if (!config.entry) body = `<div class="empty">${escape(text(hass, "no_entry"))}</div>`;
    else if (!main.length) body = `<div class="empty">${escape(text(hass, "no_entities"))}</div>`;
    else body = main.map((state) => this._point(state)).join("");
    this.shadowRoot.querySelector(".points").innerHTML = body;
  }

  _point(state) {
    const hass = this._hass;
    const kind = state.attributes.type;
    const [, icon, color] = DROPOFF.find(([k]) => k === kind) || [kind, "mdi:map-marker", "var(--primary-color)"];
    const unavailable = ["unavailable", "unknown"].includes(state.state);
    const where = [state.attributes.address, state.attributes.commune].filter(Boolean).join(", ");
    return `
      <div class="park">
        <div class="bin-icon" style="--bin:${color}"><ha-icon icon="${icon}"></ha-icon></div>
        <div class="park-text">
          <div class="bin-name">${escape(text(hass, DROPOFF_LABELS[kind] || "dropoff"))}</div>
          <div class="muted small">${escape(where)}</div>
        </div>
        <div class="distance">${unavailable ? "—" : escape(formatDistance(hass, Number(state.state)))}</div>
      </div>`;
  }

  async _search(query) {
    this._query = query;
    const words = query.trim();
    if (words.length < 2) {
      this._results = undefined;
      this._showResults();
      return;
    }
    try {
      const answer = await this._hass.callWS({
        type: "call_service",
        domain: DOMAIN,
        service: "where_to_dispose",
        service_data: { query: words, config_entry_id: this._config.entry, limit: 5 },
        return_response: true,
      });
      if (this._query !== query) return; // A newer search is running.
      this._results = (answer.response && answer.response.items) || [];
    } catch (err) {
      this._results = null;
    }
    this._showResults();
  }

  _showResults() {
    const box = this.shadowRoot && this.shadowRoot.querySelector(".results");
    if (!box) return;
    const hass = this._hass;
    if (this._results === undefined) {
      box.innerHTML = "";
    } else if (this._results === null) {
      box.innerHTML = `<div class="empty">${escape(text(hass, "search_error"))}</div>`;
    } else if (!this._results.length) {
      box.innerHTML = `<div class="empty">${escape(text(hass, "no_result"))}</div>`;
    } else {
      box.innerHTML = this._results.map((item) => this._item(item)).join("");
    }
  }

  _item(item) {
    const hass = this._hass;
    const tags = (item.destinations || [])
      .map((key) => `<span class="tag">${escape(text(hass, `dest_${key}`))}</span>`)
      .join("");
    const extra = [];
    if (item.nearest) {
      const where = `${text(hass, DROPOFF_LABELS[item.nearest.type])}, ${item.nearest.address} (${formatDistance(hass, item.nearest.distance)})`;
      extra.push(text(hass, "nearest").replace("{where}", where));
    }
    if (item.recycling_centre) extra.push(text(hass, "centre_named").replace("{name}", item.recycling_centre));
    return `
      <div class="work">
        <div class="park-text">
          <div class="bin-name">${escape(item.product)}</div>
          <div class="tags">${tags || escape(item.destination || "")}</div>
          ${extra.length ? `<div class="muted small">${extra.map(escape).join(" · ")}</div>` : ""}
          ${item.tip ? `<div class="muted small">💡 ${escape(item.tip)}</div>` : ""}
        </div>
      </div>`;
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
  .departure { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 10px; padding: 6px 0; }
  .departure + .departure { border-top: 1px solid var(--divider-color); }
  .line { min-width: 2em; padding: 2px 6px; border-radius: 6px; text-align: center; font-weight: 600; }
  .destination { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .times { display: flex; gap: 12px; justify-content: flex-end; flex-wrap: wrap; }
  .departure.by-line { grid-template-columns: auto 1fr; align-items: start; }
  .stack { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .stack .times { justify-content: flex-start; font-size: 0.95em; }
  .slot { white-space: nowrap; }
  .time.realtime { color: var(--success-color, #2e7d32); font-weight: 500; }
  .live { --mdc-icon-size: 14px; margin-right: 2px; vertical-align: text-top; }
  .late { color: var(--warning-color, #e65100); font-size: 0.85em; }
  .alert a { color: inherit; }
  .park { display: flex; align-items: center; gap: 12px; padding: 8px 0; }
  .park + .park { border-top: 1px solid var(--divider-color); }
  .park ha-icon { color: var(--secondary-text-color); flex: none; }
  .park-text { flex: 1; min-width: 0; }
  .gauge { height: 6px; border-radius: 3px; background: var(--divider-color); overflow: hidden; margin: 4px 0 2px; }
  .gauge span { display: block; height: 100%; }
  .free { display: flex; flex-direction: column; align-items: flex-end; flex: none; }
  .free .count { font-size: 1.5em; font-weight: 500; line-height: 1.1; }
  .small { font-size: 0.8em; }
  .work { display: flex; align-items: flex-start; gap: 12px; padding: 8px 0; }
  .work + .work { border-top: 1px solid var(--divider-color); }
  .work ha-icon { flex: none; margin-top: 2px; }
  .section { margin-top: 12px; padding-bottom: 2px; font-weight: 500; color: var(--secondary-text-color);
    border-bottom: 1px solid var(--divider-color); }
  .more { padding-top: 4px; }
  .distance { font-weight: 500; white-space: nowrap; }
  .search { width: 100%; box-sizing: border-box; margin: 8px 0; padding: 8px 10px; border-radius: 8px;
    border: 1px solid var(--divider-color); background: var(--card-background-color, #fff);
    color: var(--primary-text-color); font: inherit; }
  .tags .tag { margin-left: 0; margin-right: 4px; display: inline-block; margin-top: 2px; }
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
  {
    type: "data-angers-irigo-card",
    element: DataAngersIrigoCard,
    name: "Data Angers — Irigo stop",
    description: "Next departures by line, real time and disruptions at an Irigo stop.",
  },
  {
    type: "data-angers-parking-card",
    element: DataAngersParkingCard,
    name: "Data Angers — Car parks",
    description: "Free spaces and occupancy of Angers car parks, in real time.",
  },
  {
    type: "data-angers-dropoff-card",
    element: DataAngersDropoffCard,
    name: "Data Angers — Drop-off points",
    description: "Closest glass, recycling, food waste and textile bins of a place, and where to dispose of a waste.",
  },
  {
    type: "data-angers-works-card",
    element: DataAngersWorksCard,
    name: "Data Angers — Roadworks",
    description: "Roadworks and their impact on traffic around a place or a zone, in Angers.",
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
