
from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator, ConfigDict


class EventCreate(BaseModel):

    event_id: str = Field(min_length=1, max_length=255)

    tenant_id: str = Field(min_length=1, max_length=255)

    source: str = Field(min_length=1, max_length=100)

    event_type: str = Field(min_length=1, max_length=100)

    timestamp: datetime

    payload: dict = Field(default_factory=dict)

    model_config = ConfigDict(extra="forbid")

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, value):

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include a timezone")

        return value.astimezone(timezone.utc)


class EventResponse(BaseModel):

    event_id: str
    tenant_id: str
    source: str
    event_type: str
    timestamp: datetime
    payload: dict
    created_at: datetime


from pydantic import BaseModel, Field

class EventBulkCreate(BaseModel):
    events: list[EventCreate] = Field(
        min_length=1,
        max_length=5000
    )