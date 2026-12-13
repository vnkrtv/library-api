from typing import Annotated, Generic, Literal, TypeVar

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)
from typing_extensions import Self

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Password = Annotated[str, StringConstraints(min_length=10, max_length=128)]
Status = Literal["planned", "reading", "read"]
PositiveID = Annotated[int, Field(gt=0)]
IDs = Annotated[list[PositiveID], Field(min_length=1, max_length=20)]
T = TypeVar("T")


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class Patch(Schema):
    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Provide at least one field")
        for field in self.model_fields_set:
            if getattr(self, field) is None and field not in {
                "content",
                "birth_year",
            }:
                raise ValueError(f"{field} cannot be null")
        return self


class Page(Schema, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
