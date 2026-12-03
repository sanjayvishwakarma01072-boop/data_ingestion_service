
from sqlalchemy import (
    String,
    DateTime,
    Index,
    func
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from datetime import datetime



class Event(Base):

    __tablename__ = "events"

    # Unique event ID
    event_id: Mapped[str] = mapped_column(
        String(255),
        primary_key=True
    )

    # Company or customer ID
    tenant_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Event source: web, mobile, device
    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    # Event type: click, view, error
    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    # Event occurrence time in UTC
    timestamp: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    # Additional event information
    payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict
    )

    # Server-generated creation time
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )


    # Database indexes for faster queries
    __table_args__ = (
        Index(
            "ix_events_tenant_timestamp",
            "tenant_id",
            "timestamp"
        ),
        Index(
            "ix_events_tenant_source_type_timestamp",
            "tenant_id",
            "source",
            "event_type",
            "timestamp"
        ),
    )
