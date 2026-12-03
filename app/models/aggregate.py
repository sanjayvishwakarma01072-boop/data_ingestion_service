
from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Index,
    CheckConstraint,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from datetime import datetime


class Aggregate(Base):

    __tablename__ = "aggregates"

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    tenant_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    bucket_start: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    # minute or hour
    bucket_size: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    event_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )

    first_seen: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    last_seen: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "bucket_size IN ('minute', 'hour')",
            name="ck_aggregates_bucket_size"
        ),
        Index(
            "ix_aggregates_tenant_bucket",
            "tenant_id",
            "bucket_start"
        ),
    )
