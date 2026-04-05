from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from zeep import Client
from zeep.exceptions import Fault
from zeep.helpers import serialize_object
from zeep.xsd import ComplexType, Element, String

from app.core.config import get_settings
from app.schemas.board import BoardResponse, BoardService, ServiceStatus

UK_TZ = ZoneInfo("Europe/London")


@dataclass
class RailBoardParams:
    from_code: str
    to_code: str
    board_type: str
    when: datetime


class RailProviderService:
    """Fetch live rail boards from Darwin LDBWS, with demo fallback if unconfigured."""

    def get_board(self, params: RailBoardParams) -> BoardResponse:
        settings = get_settings()

        if settings.darwin_ldbws_token:
            return self._get_live_board(params, settings.darwin_ldbws_token, settings.darwin_ldbws_wsdl)

        return self._get_demo_board(params)

    def _get_live_board(self, params: RailBoardParams, token: str, wsdl_url: str) -> BoardResponse:
        try:
            client = Client(wsdl_url)
            response = self._call_ldbws(client, token, params)
        except Fault as exc:
            raise HTTPException(status_code=502, detail=f"Darwin LDBWS fault: {exc.message}") from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Darwin LDBWS request failed: {exc}") from exc

        payload = serialize_object(response, target_cls=dict) or {}
        board = _extract_services(payload.get("trainServices"))
        generated_at = _coerce_datetime(payload.get("generatedAt")) or datetime.now(timezone.utc)

        services = [self._map_service(service, params.board_type, generated_at) for service in board]

        return BoardResponse(
            mode="live",
            generatedAt=generated_at,
            services=services,
        )

    def _call_ldbws(self, client: Client, token: str, params: RailBoardParams) -> Any:
        access_token = Element(
            "{http://thalesgroup.com/RTTI/2013-11-28/Token/types}AccessToken",
            ComplexType(
                [
                    Element(
                        "{http://thalesgroup.com/RTTI/2013-11-28/Token/types}TokenValue",
                        String(),
                    )
                ]
            ),
        )
        header = access_token(TokenValue=token)

        operation_name = (
            "GetArrBoardWithDetails" if params.board_type == "arrivals" else "GetDepBoardWithDetails"
        )
        operation = getattr(client.service, operation_name)

        filter_type = "from" if params.board_type == "arrivals" else "to"
        time_offset = _time_offset_minutes(params.when)

        return operation(
            numRows=6,
            crs=params.from_code,
            filterCrs=params.to_code,
            filterType=filter_type,
            timeOffset=time_offset,
            timeWindow=120,
            _soapheaders=[header],
        )

    def _map_service(
        self,
        service: dict[str, Any],
        board_type: str,
        generated_at: datetime,
    ) -> BoardService:
        scheduled_time = service.get("sta") if board_type == "arrivals" else service.get("std")
        estimated_time = service.get("eta") if board_type == "arrivals" else service.get("etd")
        actual_time = service.get("ata") if board_type == "arrivals" else service.get("atd")

        destination_key = "origin" if board_type == "arrivals" else "destination"
        current_destination_key = "currentOrigins" if board_type == "arrivals" else "currentDestinations"
        calling_points = _service_calling_points(service, board_type)

        return BoardService(
            id=service.get("serviceID") or service.get("rsid") or "unknown-service",
            scheduledTime=scheduled_time or "--:--",
            relativeTime=_relative_time_label(scheduled_time, estimated_time, actual_time, generated_at),
            destination=_service_location_label(
                service.get(current_destination_key) or service.get(destination_key)
            ),
            operator=service.get("operator") or "Unknown operator",
            platform=service.get("platform"),
            status=_map_status(service, estimated_time, actual_time, board_type),
            callingPoints=calling_points,
        )

    def _get_demo_board(self, params: RailBoardParams) -> BoardResponse:
        generated_at = datetime.now(timezone.utc)
        destination = params.from_code if params.board_type == "arrivals" else params.to_code
        via_station = params.to_code if params.board_type == "arrivals" else params.from_code

        services = []
        for index in range(6):
            service_time = params.when + timedelta(minutes=index * 11 + 4)
            services.append(
                BoardService(
                    id=f"{params.from_code}-{params.to_code}-{index}",
                    scheduledTime=service_time.strftime("%H:%M"),
                    relativeTime=_relative_minutes_label(service_time, generated_at),
                    destination=destination,
                    operator="Demo Rail",
                    platform=str((index % 12) + 1),
                    status=_pick_status(index),
                    callingPoints=_dedupe_points([via_station, "Next stop", destination]),
                )
            )

        return BoardResponse(
            mode="demo",
            generatedAt=generated_at,
            services=services,
        )


def _pick_status(index: int) -> ServiceStatus:
    if index == 4:
        return ServiceStatus(label="Cancelled", variant="cancelled")

    if index % 3 == 0:
        return ServiceStatus(label="On time", variant="ontime")

    return ServiceStatus(label=f"Expected +{index + 1} min", variant="late")


def _relative_minutes_label(service_time: datetime, now: datetime) -> str:
    minutes = max(0, round((service_time - now).total_seconds() / 60))

    if minutes <= 0:
        return "Due"

    if minutes == 1:
        return "1 min"

    return f"{minutes} mins"


def _dedupe_points(points: list[str]) -> list[str]:
    return list(dict.fromkeys(points))


def _time_offset_minutes(requested_time: datetime) -> int:
    now = datetime.now(timezone.utc)
    delta_minutes = int(round((requested_time - now).total_seconds() / 60))
    return max(-119, min(119, delta_minutes))


def _coerce_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)

    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)

    return None


def _service_location_label(locations: Any) -> str:
    names = _service_location_names(locations)
    return " / ".join(names) if names else "Unknown destination"


def _service_location_names(locations: Any) -> list[str]:
    if isinstance(locations, dict) and "location" in locations:
        items = _as_list(locations.get("location"))
    else:
        items = _as_list(locations)
    names = []

    for item in items:
        if isinstance(item, dict):
            name = item.get("locationName")
            if name:
                names.append(name)

    return names


def _calling_point_names(groups: Any) -> list[str]:
    names: list[str] = []

    for group in _as_list(groups):
        points = []
        if isinstance(group, dict):
            if "callingPointList" in group:
                points = []
                for point_group in _as_list(group.get("callingPointList")):
                    if isinstance(point_group, dict):
                        points.extend(_as_list(point_group.get("callingPoint")))
            else:
                points = _as_list(group.get("callingPoint"))

        for point in points:
            if isinstance(point, dict):
                name = point.get("locationName")
                if name:
                    names.append(name)

    return _dedupe_points(names)


def _service_calling_points(service: dict[str, Any], board_type: str) -> list[str]:
    if board_type == "arrivals":
        points = _calling_point_names(service.get("previousCallingPoints"))
        if points:
            return points
        return _service_location_names(service.get("origin"))

    points = _calling_point_names(service.get("subsequentCallingPoints"))
    if points:
        return points
    return _service_location_names(service.get("destination"))


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _extract_services(train_services: Any) -> list[dict[str, Any]]:
    if train_services is None:
        return []

    if isinstance(train_services, dict):
        services = train_services.get("service")
        return [item for item in _as_list(services) if isinstance(item, dict)]

    return [item for item in _as_list(train_services) if isinstance(item, dict)]


def _map_status(
    service: dict[str, Any],
    estimated_time: str | None,
    actual_time: str | None,
    board_type: str,
) -> ServiceStatus:
    if service.get("isCancelled") or estimated_time == "Cancelled":
        return ServiceStatus(label="Cancelled", variant="cancelled")

    if actual_time:
        if ":" in actual_time:
            action = "Arrived" if board_type == "arrivals" else "Departed"
            return ServiceStatus(label=f"{action} {actual_time}", variant="ontime")
        return ServiceStatus(label=actual_time, variant="ontime")

    if estimated_time == "On time":
        return ServiceStatus(label="On time", variant="ontime")

    if estimated_time and ":" in estimated_time:
        return ServiceStatus(label=f"Expected {estimated_time}", variant="late")

    if estimated_time:
        lowered = estimated_time.lower()
        if lowered == "delayed":
            return ServiceStatus(label="Delayed", variant="late")
        return ServiceStatus(label=estimated_time, variant="late")

    return ServiceStatus(label="Scheduled", variant="ontime")


def _relative_time_label(
    scheduled_time: str | None,
    estimated_time: str | None,
    actual_time: str | None,
    generated_at: datetime,
) -> str:
    if actual_time == "On time":
        actual_time = None

    if actual_time and ":" in actual_time:
        return _minutes_until_label(actual_time, generated_at)

    if estimated_time == "On time":
        if scheduled_time and ":" in scheduled_time:
            return _minutes_until_label(scheduled_time, generated_at)
        return "On time"

    if estimated_time == "Cancelled":
        return "Cancelled"

    if estimated_time == "Delayed":
        return "Delayed"

    if estimated_time and ":" in estimated_time:
        return _minutes_until_label(estimated_time, generated_at)

    if scheduled_time and ":" in scheduled_time:
        return _minutes_until_label(scheduled_time, generated_at)

    return "Check status"


def _minutes_until_label(clock_time: str, generated_at: datetime) -> str:
    service_time = _clock_time_to_datetime(clock_time, generated_at)
    minutes = round((service_time - generated_at.astimezone(UK_TZ)).total_seconds() / 60)

    if minutes <= 0:
        return "Due"

    if minutes == 1:
        return "1 min"

    return f"{minutes} mins"


def _clock_time_to_datetime(clock_time: str, reference: datetime) -> datetime:
    hour, minute = [int(part) for part in clock_time.split(":", 1)]
    local_reference = reference.astimezone(UK_TZ)
    candidate = local_reference.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # Boards around midnight can refer to services just after or just before the date boundary.
    if candidate - local_reference > timedelta(hours=12):
        candidate -= timedelta(days=1)
    elif local_reference - candidate > timedelta(hours=12):
        candidate += timedelta(days=1)

    return candidate
