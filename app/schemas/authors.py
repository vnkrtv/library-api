"""Authors input and output contracts."""

from typing import Annotated

from pydantic import (
    Field,
    StringConstraints,
    field_validator,
)

from app.schemas.base import Patch, Schema


class AuthorCreate(Schema):
    name: str = Field(min_length=1, max_length=200)
    birth_year: int | None = Field(default=None, ge=1, le=9999)
    biography: str = Field(default="", max_length=10000)

    @field_validator("name")
    @classmethod
    def nonblank_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Name must not be blank")
        return value.strip()


class AuthorPatch(Patch):
    name: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, min_length=1, max_length=200
            ),
        ]
        | None
    ) = None
    birth_year: int | None = Field(default=None, ge=1, le=9999)
    biography: str | None = Field(default=None, max_length=10000)


class AuthorOut(AuthorCreate):
    id: int
    owner_id: int
