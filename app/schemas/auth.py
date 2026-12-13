"""Auth input and output contracts."""

from pydantic import (
    Field,
    field_validator,
)

from app.schemas.base import Name, Password, Schema


class Credentials(Schema):
    username: str = Field(
        min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$"
    )
    password: Password

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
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
