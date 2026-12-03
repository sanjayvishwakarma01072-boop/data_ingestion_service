
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import models so SQLAlchemy registers their tables
from app.models.event import Event
from app.models.aggregate import Aggregate
