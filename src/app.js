import { QUICK_ROUTES } from "./data/quick-routes.js";
import { STATIONS } from "./data/stations.js";
import { formatDateTimeLocal, formatStationLabel } from "./lib/formatters.js";
import { loadRecentSearch, saveRecentSearch } from "./lib/storage.js";
import { fetchBoard } from "./services/board-api.js";
import { renderEmptyState, renderLoadingState, renderResults } from "./ui/render.js";

const form = document.querySelector("#search-form");
const fromInput = document.querySelector("#from-station");
const toInput = document.querySelector("#to-station");
const timeInput = document.querySelector("#journey-time");
const stationOptions = document.querySelector("#station-options");
const swapButton = document.querySelector("#swap-button");
const quickRouteList = document.querySelector("#quick-route-list");
const resultsTitle = document.querySelector("#results-title");
const resultsSubtitle = document.querySelector("#results-subtitle");
const resultsMeta = document.querySelector("#results-meta");
const resultsList = document.querySelector("#results-list");
const statusBanner = document.querySelector("#status-banner");
const modePill = document.querySelector("#mode-pill");

const view = {
  modePill,
  resultsTitle,
  resultsSubtitle,
  resultsMeta,
  resultsList,
  statusBanner,
};

const stationLookup = new Map(
  STATIONS.flatMap((station) => [
    [station.name.toLowerCase(), station],
    [`${station.name} (${station.code})`.toLowerCase(), station],
    [station.code.toLowerCase(), station],
  ]),
);

function populateStations() {
  stationOptions.innerHTML = STATIONS.map(
    (station) => `<option value="${formatStationLabel(station)}"></option>`,
  ).join("");
}

function populateQuickRoutes() {
  quickRouteList.innerHTML = QUICK_ROUTES.map(
    ([from, to]) =>
      `<button type="button" class="quick-route-button" data-from="${from}" data-to="${to}">${from} to ${to}</button>`,
  ).join("");

  quickRouteList.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      fromInput.value = formatStationLabel(resolveStation(button.dataset.from));
      toInput.value = formatStationLabel(resolveStation(button.dataset.to));
      form.requestSubmit();
    });
  });
}

function resolveStation(value) {
  return stationLookup.get(String(value).trim().toLowerCase()) || null;
}

async function handleSearch(event) {
  event.preventDefault();

  const formData = new FormData(form);
  const from = resolveStation(formData.get("fromStation"));
  const to = resolveStation(formData.get("toStation"));
  const boardType = formData.get("boardType");
  const when = new Date(formData.get("journeyTime"));

  if (!from || !to) {
    renderEmptyState(resultsList, "Choose stations from the list so we can map them to rail codes.");
    return;
  }

  if (from.code === to.code) {
    renderEmptyState(resultsList, "Pick two different stations so the board has a real route to follow.");
    return;
  }

  renderLoadingState(resultsList, from, to);

  try {
    const payload = await fetchBoard({ from, to, when, boardType });
    renderResults(view, { from, to, boardType, payload });
    saveRecentSearch({ from: formatStationLabel(from), to: formatStationLabel(to), boardType });
  } catch (error) {
    renderEmptyState(resultsList, `We couldn't load the board just now. ${error.message}`);
  }
}

function hydrateDefaults() {
  populateStations();
  populateQuickRoutes();
  timeInput.value = formatDateTimeLocal(new Date());

  const previous = loadRecentSearch();

  if (previous) {
    fromInput.value = previous.from;
    toInput.value = previous.to;
    const radio = form.querySelector(`input[name="boardType"][value="${previous.boardType}"]`);

    if (radio) {
      radio.checked = true;
    }
  } else {
    fromInput.value = formatStationLabel(resolveStation("London Waterloo"));
    toInput.value = formatStationLabel(resolveStation("Woking"));
  }

  renderEmptyState(resultsList, "Start with a route on the left, or tap one of the popular routes.");
}

swapButton.addEventListener("click", () => {
  const currentFrom = fromInput.value;
  fromInput.value = toInput.value;
  toInput.value = currentFrom;
});

form.addEventListener("submit", handleSearch);

hydrateDefaults();
