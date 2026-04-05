export function formatStationLabel(station) {
  return `${station.name} (${station.code})`;
}

export function formatDateTimeLocal(date) {
  const offset = date.getTimezoneOffset();
  const local = new Date(date.getTime() - offset * 60000);
  return local.toISOString().slice(0, 16);
}

export function minutesFromNowLabel(minutes) {
  if (minutes <= 0) {
    return "Due";
  }

  if (minutes === 1) {
    return "1 min";
  }

  return `${minutes} mins`;
}

export function formatClock(date) {
  return new Intl.DateTimeFormat("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatBoardType(boardType) {
  return boardType === "arrivals" ? "Arrivals" : "Departures";
}
