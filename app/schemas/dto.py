"""Explicit request and response schemas, including PATCH null semantics."""

from datetime import datetime
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Password = Annotated[str, StringConstraints(min_length=10, max_length=128)]
Status = Literal["planned", "reading", "read"]
PositiveID = Annotated[int, Field(gt=0)]
IDs = Annotated[list[PositiveID], Field(min_length=1, max_length=20)]


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class Patch(Schema):
    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field")
        for field in self.model_fields_set:
            if getattr(self, field) is None and field not in {
                "content",
                "birth_year",
            }:
                raise ValueError(f"{field} cannot be null")
        return self


class Credentials(Schema):
    username: str = Field(
        min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$"
    )
    password: Password

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value):
        return value.lower()


class Register(Credentials):
    first_name: Name
    last_name: Name


class UserOut(Schema):
    id: int
    username: str
    first_name: str
    last_name: str


class Tokens(Schema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshIn(Schema):
    refresh_token: str = Field(min_length=20, max_length=200)


class PasswordChange(Schema):
    old_password: Password
    new_password: Password


class AuthorCreate(Schema):
    name: str = Field(min_length=1, max_length=200)
    birth_year: int | None = Field(default=None, ge=1, le=9999)
    biography: str = Field(default="", max_length=10000)

    @field_validator("name")
    @classmethod
    def nonblank_name(cls, value):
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


class CategoryCreate(Schema):
    name: Name

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value):
        return value.casefold()


class CategoryOut(CategoryCreate):
    id: int
    owner_id: int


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
    def distinct_ids(cls, value):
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
    def distinct_ids(cls, value):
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


class ReviewCreate(Schema):
    rating: int = Field(ge=1, le=5, strict=True)
    text: str = Field(min_length=1, max_length=5000)

    @field_validator("text")
    @classmethod
    def nonblank_text(cls, value):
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


T = TypeVar("T")


class Page(Schema, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class Recommendation(Schema):
    book: BookOut
    score: int
    reason: str
