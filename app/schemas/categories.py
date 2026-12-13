"""Categories input and output contracts."""

from pydantic import (
    field_validator,
)

from app.schemas.base import Name, Schema


class CategoryCreate(Schema):
    name: Name

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value):
        return value.casefold()


class CategoryOut(CategoryCreate):
    id: int
    owner_id: int
