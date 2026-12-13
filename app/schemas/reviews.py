"""Reviews input and output contracts."""

from datetime import datetime
from typing import Annotated

from pydantic import (
    Field,
    StringConstraints,
    field_validator,
)

from app.schemas.base import (
    Patch,
    Schema,
)


class ReviewCreate(Schema):
    rating: int = Field(ge=1, le=5, strict=True)
    text: str = Field(min_length=1, max_length=5000)

    @field_validator("text")
    @classmethod
    def nonblank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Review must not be blank")
        return value.strip()


class ReviewPatch(Patch):
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)
    text: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, min_length=1, max_length=5000
            ),
        ]
        | None
    ) = None


class ReviewOut(ReviewCreate):
    id: int
    book_id: int
    user_id: int
    created_at: datetime
