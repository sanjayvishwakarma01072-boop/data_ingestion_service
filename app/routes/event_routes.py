
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.schemas.event_schema import EventCreate
from app.schemas.event_schema import EventBulkCreate
from app.services.event_service import create_bulk_events, create_event, get_events
from datetime import datetime, timezone

from fastapi import Query, HTTPException



router = APIRouter(
    prefix="/events",
    tags=["Events"]
)


@router.post("")
async def add_event(
    event_data: EventCreate,
    db: AsyncSession = Depends(get_db)
):

    result = await create_event(db, event_data)

    if result["created"]:

        return JSONResponse(
            status_code=201,
            content=result
        )

    return JSONResponse(
        status_code=200,
        content=result
    )


@router.post("/bulk")
async def add_bulk_events(
    bulk_data: EventBulkCreate,
    db: AsyncSession = Depends(get_db)
):

    result = await create_bulk_events(
        db,
        bulk_data.events
    )

    return result

@router.get("")
async def list_events(
    tenant_id: str = Query(...),
    source: str | None = None,
    event_type: str | None = None,
    from_time: datetime | None = Query(None, alias="from"),
    to_time: datetime | None = Query(None, alias="to"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    # Require timezone-aware timestamps
    for value in (from_time, to_time):
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise HTTPException(
                status_code=422,
                detail="Timestamps must include a timezone"
            )

    # Convert timestamps to UTC
    if from_time:
        from_time = from_time.astimezone(timezone.utc)

    if to_time:
        to_time = to_time.astimezone(timezone.utc)

    if from_time and to_time and from_time > to_time:
        raise HTTPException(
            status_code=422,
            detail="'from' must be earlier than or equal to 'to'"
        )

    return await get_events(
        db=db,
        tenant_id=tenant_id,
        source=source,
        event_type=event_type,
        from_time=from_time,
        to_time=to_time,
        limit=limit,
        offset=offset
    )