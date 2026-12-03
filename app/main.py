
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import engine, get_db
from app.database.base import Base
from app.models import Event, Aggregate

from app.routes.event_routes import router as event_router



@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create database tables during development
    async with engine.begin() as connection:

        await connection.run_sync(
            Base.metadata.create_all
        )

    print("Database tables created successfully")

    yield

    await engine.dispose()

    print("Database connections closed")



app = FastAPI(
    title="Data Ingestion and Aggregation Service",
    description="Backend API for receiving and aggregating events",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(event_router)

@app.get("/")
async def home():

    return {
        "message": "Data Ingestion Service is running!"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "data-ingestion-service"
    }


@app.get("/ready")
async def ready():

    try:

        async with engine.connect() as connection:

            await connection.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected"
        }

    except SQLAlchemyError:

        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )


@app.get("/metrics")
async def get_metrics(db: AsyncSession = Depends(get_db)):
    minute_bucket = func.date_trunc("minute", Event.created_at)
    minute_query = (
        select(
            minute_bucket.label("time"),
            func.count(Event.event_id).label("count")
        )
        .group_by(minute_bucket)
        .order_by(minute_bucket)
    )
    minute_result = await db.execute(minute_query)
    minute_metrics = minute_result.all()

    hour_bucket = func.date_trunc("hour", Event.created_at)
    hour_query = (
        select(
            hour_bucket.label("time"),
            func.count(Event.event_id).label("count")
        )
        .group_by(hour_bucket)
        .order_by(hour_bucket)
    )
    hour_result = await db.execute(hour_query)
    hour_metrics = hour_result.all()

    return {
        "minute_metrics": [
            {"time": row.time, "count": row.count}
            for row in minute_metrics
        ],
        "hour_metrics": [
            {"time": row.time, "count": row.count}
            for row in hour_metrics
        ]
    }