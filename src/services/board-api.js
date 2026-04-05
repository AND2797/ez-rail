import { formatClock, minutesFromNowLabel } from "../lib/formatters.js";

function pickStatus(index) {
  if (index === 4) {
    return { label: "Cancelled", variant: "cancelled" };
  }

  if (index % 3 === 0) {
    return { label: "On time", variant: "ontime" };
  }

  return { label: `Expected +${index + 1} min`, variant: "late" };
}

function generateDemoServices({ from, to, when, boardType }) {
  const services = [];
  const baseTime = new Date(when);
  const boardDestination = boardType === "arrivals" ? from.name : to.name;
  const viaStation = boardType === "arrivals" ? to.name : from.name;

  for (let index = 0; index < 6; index += 1) {
    const serviceTime = new Date(baseTime.getTime() + (index * 11 + 4) * 60000);
    const status = pickStatus(index);
    const operator = index % 2 === 0 ? "South Western Railway" : "CrossCountry";
    const callingPoints = [viaStation, "Next stop", boardDestination].filter(
      (point, pointIndex, all) => all.indexOf(point) === pointIndex,
    );

    services.push({
      id: `${from.code}-${to.code}-${index}`,
      scheduledTime: formatClock(serviceTime),
      relativeTime: minutesFromNowLabel(
        Math.max(0, Math.round((serviceTime - new Date()) / 60000)),
      ),
      destination: boardDestination,
      boardType,
      operator,
      platform: `${(index % 12) + 1}`,
      status,
      callingPoints,
    });
  }

  return services;
}

export async function fetchBoard(params) {
  const liveApiBase = window.RAILBOARD_API_BASE;

  if (!liveApiBase) {
    return {
      mode: "demo",
      generatedAt: new Date().toISOString(),
      services: generateDemoServices(params),
    };
  }

  const query = new URLSearchParams({
    from: params.from.code,
    to: params.to.code,
    boardType: params.boardType,
    when: params.when.toISOString(),
  });

  const response = await fetch(`${liveApiBase}/board?${query.toString()}`);

  if (!response.ok) {
    throw new Error(`Board request failed with ${response.status}`);
  }

  return response.json();
}
