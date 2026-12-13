"""Favorites input and output contracts."""

from datetime import datetime

from app.schemas.base import (
    PositiveID,
    Schema,
    Status,
)


class FavoriteCreate(Schema):
    book_id: PositiveID
    status: Status = "planned"


class FavoritePatch(Schema):
    status: Status


class FavoriteOut(Schema):
    id: int
    book_id: int
    user_id: int
    status: Status
    added_at: datetime
