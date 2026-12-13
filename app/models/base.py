from datetime import datetime

from sqlalchemy.orm import DeclarativeBase


def utcnow() -> datetime:
    """SQLite timestamps are stored as naive UTC, consistently everywhere."""
    return datetime.utcnow()


class Base(DeclarativeBase):
    pass
