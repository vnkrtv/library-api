"""Books input and output contracts."""

from typing import Annotated

from pydantic import (
    Field,
    StringConstraints,
    field_validator,
)

from app.schemas.authors import AuthorOut
from app.schemas.base import IDs, Patch, Schema
from app.schemas.categories import CategoryOut


class BookCreate(Schema):
    title: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=300),
    ]
    description: str = Field(default="", max_length=10000)
    year: int = Field(ge=1, le=9999)
    content: str | None = Field(default=None, max_length=1_000_000)
    author_ids: IDs
    category_ids: IDs

    @field_validator("author_ids", "category_ids")
    @classmethod
    def distinct_ids(cls, value: list[int]) -> list[int]:
        if len(set(value)) != len(value):
            raise ValueError("Identifiers must be distinct")
        return value


class BookPatch(Patch):
    title: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, min_length=1, max_length=300
            ),
        ]
        | None
    ) = None
    description: str | None = Field(default=None, max_length=10000)
    year: int | None = Field(default=None, ge=1, le=9999)
    content: str | None = Field(default=None, max_length=1_000_000)
    author_ids: IDs | None = None
    category_ids: IDs | None = None

    @field_validator("author_ids", "category_ids")
    @classmethod
    def distinct_ids(cls, value: list[int] | None) -> list[int] | None:
        if value is not None and len(set(value)) != len(value):
            raise ValueError("Identifiers must be distinct")
        return value


class BookOut(Schema):
    id: int
    title: str
    description: str
    year: int
    owner_id: int
    authors: list[AuthorOut]
    categories: list[CategoryOut]
    rating: float | None = None
    review_count: int = 0


class BookContent(Schema):
    book_id: int
    content: str
