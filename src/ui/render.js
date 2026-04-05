import { formatBoardType } from "../lib/formatters.js";

export function renderEmptyState(resultsList, message) {
  resultsList.innerHTML = `
    <div class="empty-state">
      <h3>No board yet</h3>
      <p>${message}</p>
    </div>
  `;
}

export function renderLoadingState(resultsList, from, to) {
  resultsList.innerHTML = `
    <div class="empty-state">
      <h3>Loading board</h3>
      <p>Pulling together the next services for ${from.name} and ${to.name}.</p>
    </div>
  `;
}

export function renderResults(elements, { from, to, boardType, payload }) {
  const {
    modePill,
    resultsTitle,
    resultsSubtitle,
    resultsMeta,
    resultsList,
    statusBanner,
  } = elements;

  const modeLabel = payload.mode === "live" ? "Live API" : "Demo timetable";

  resultsTitle.textContent = `${formatBoardType(boardType)}: ${from.name} ⇄ ${to.name}`;
  resultsSubtitle.textContent =
    boardType === "arrivals"
      ? `Showing trains arriving at ${from.name} from ${to.name}.`
      : `Showing trains leaving ${from.name} towards ${to.name}.`;

  statusBanner.textContent =
    payload.mode === "live"
      ? "Live data is connected through your backend proxy."
      : "Demo mode is active. Results are generated locally for design and product development.";

  modePill.textContent = modeLabel;

  resultsMeta.hidden = false;
  resultsMeta.textContent = `Updated ${new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(payload.generatedAt))}`;

  resultsList.innerHTML = payload.services
    .map((service) => {
      const statusClass = service.status.variant || "ontime";

      return `
        <article class="service-card">
          <div class="service-topline">
            <div class="service-time">
              <strong>${service.scheduledTime}</strong>
              <span>${service.relativeTime}</span>
            </div>
            <div class="service-platform">Platform ${service.platform || "TBC"}</div>
          </div>
          <div>
            <h3 class="service-destination">${service.destination}</h3>
            <p class="service-stop-summary">Calling at ${service.callingPoints.join(", ")}</p>
          </div>
          <div class="service-bottomline">
            <span class="service-operator">${service.operator}</span>
            <span class="service-status ${statusClass}">${service.status.label}</span>
          </div>
        </article>
      `;
    })
    .join("");
}
