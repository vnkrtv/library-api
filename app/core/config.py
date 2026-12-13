"""Application settings; secrets are never included in API responses."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+asyncpg://library:library@127.0.0.1:15432/library"
    )
    # A missing secret deliberately prevents startup, rather than using a
    # publicly known default signing key.
    jwt_secret: SecretStr = Field(min_length=32)
    access_token_minutes: int = Field(default=15, ge=1)
    refresh_token_days: int = Field(default=7, ge=1)
    redis_url: str | None = None
    login_limit: int = Field(default=10, ge=1)
    login_window_seconds: int = Field(default=60, ge=1)
    auto_migrate: bool = True
