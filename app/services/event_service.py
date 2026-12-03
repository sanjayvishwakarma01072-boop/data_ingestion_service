from datetime import datetime
from sqlalchemy import select, func
from app.models.event import Event
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.event_schema import EventCreate


async def create_event(
    db: AsyncSession,
    event_data: EventCreate
):

    # Convert Pydantic data into dictionary
    event_values = event_data.model_dump()

    # PostgreSQL insert with duplicate protection
    statement = (
        insert(Event)
        .values(**event_values)
        .on_conflict_do_nothing(
            index_elements=[Event.event_id]
        )
        .returning(Event.event_id)
    )

    try:

        result = await db.execute(statement)

        inserted_event_id = result.scalar_one_or_none()

        await db.commit()

        if inserted_event_id is None:
            return {
                "created": False,
                "message": "Event already exists",
                "event_id": event_data.event_id
            }

        return {
            "created": True,
            "message": "Event created successfully",
            "event_id": inserted_event_id
        }

    except Exception:

        await db.rollback()
        raise


from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event


async def create_bulk_events(db: AsyncSession, events):

    total_events = len(events)
    created_count = 0

    try:
        # Process events in batches of 500
        batch_size = 500

        for start in range(0, total_events, batch_size):

            batch = events[start:start + batch_size]

            event_values = [
                event.model_dump()
                for event in batch
            ]

            statement = (
                insert(Event)
                .values(event_values)
                .on_conflict_do_nothing(
                    index_elements=[Event.event_id]
                )
                .returning(Event.event_id)
            )

            result = await db.execute(statement)

            inserted_ids = result.scalars().all()

            created_count += len(inserted_ids)

        await db.commit()

        return {
            "total_events": total_events,
            "created_count": created_count,
            "duplicate_count": total_events - created_count,
            "message": "Bulk ingestion completed successfully"
        }

    except Exception:
        await db.rollback()
        raise
    
    

async def get_events(
    db: AsyncSession,
    tenant_id: str,
    source: str | None = None,
    event_type: str | None = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    limit: int = 100,
    offset: int = 0
):
    query = select(Event).where(
        Event.tenant_id == tenant_id
    )

    # Apply optional filters
    if source:
        query = query.where(Event.source == source)

    if event_type:
        query = query.where(Event.event_type == event_type)

    if from_time:
        query = query.where(Event.timestamp >= from_time)

    if to_time:
        query = query.where(Event.timestamp <= to_time)

    # Count matching records
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Stable sorting and pagination
    query = (
        query
        .order_by(Event.timestamp.asc(), Event.event_id.asc())
        .limit(limit)
        .offset(offset)
    )

    result = await db.execute(query)
    events = result.scalars().all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "events": [
            {
                "event_id": event.event_id,
                "tenant_id": event.tenant_id,
                "source": event.source,
                "event_type": event.event_type,
                "timestamp": event.timestamp.isoformat(),
                "payload": event.payload,
                "created_at": event.created_at.isoformat()
            }
            for event in events
        ]
    }