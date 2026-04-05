from datetime import datetime, timezone

from fastapi import APIRouter, Query

from app.schemas.board import BoardResponse
from app.services.rail_provider import RailBoardParams, RailProviderService

router = APIRouter(tags=["board"])


@router.get("/board", response_model=BoardResponse)
async def get_board(
    from_code: str = Query(..., alias="from", min_length=3, max_length=3),
    to: str = Query(..., min_length=3, max_length=3),
    board_type: str = Query(..., alias="boardType", pattern="^(departures|arrivals)$"),
    when: datetime = Query(...),
) -> BoardResponse:
    service = RailProviderService()
    params = RailBoardParams(
        from_code=from_code.upper(),
        to_code=to.upper(),
        board_type=board_type,
        when=when.astimezone(timezone.utc),
    )
    return service.get_board(params)
