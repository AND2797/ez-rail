from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ServiceStatus(BaseModel):
    label: str
    variant: Literal["ontime", "late", "cancelled"]


class BoardService(BaseModel):
    id: str
    scheduledTime: str
    relativeTime: str
    destination: str
    operator: str
    platform: str | None = None
    status: ServiceStatus
    callingPoints: list[str]


class BoardResponse(BaseModel):
    mode: Literal["demo", "live"]
    generatedAt: datetime
    services: list[BoardService]
