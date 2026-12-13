"""Migration fidelity, limiter expiry and Redis integration contract."""

import asyncio
import inspect
from unittest.mock import AsyncMock, patch

import fakeredis.aioredis
import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from fastapi import FastAPI
from fastapi.routing import APIRoute
from httpx import AsyncClient
from redis.exceptions import ConnectionError
from sqlalchemy import inspect as inspect_database

from alembic import command
from app.core.config import Settings
from app.core.exceptions import RateLimited, Unavailable
from app.infra.database.session import build_engine, migrate
from app.infra.redis.rate_limit import LoginLimiter
from app.main import create_app
from app.models import Base


async def test_health_schema_and_async_endpoints(
    client: AsyncClient, app: FastAPI
) -> None:
    response = await client.get("/health")
    assert response.status_code == 200 and response.json() == {"status": "ok"}
    schema = await client.get("/openapi.json")
    assert schema.status_code == 200
    assert "/api/v1/books" in schema.json()["paths"]
    for route in app.routes:
        if isinstance(route, APIRoute):
            assert inspect.iscoroutinefunction(route.endpoint), route.path


async def test_migrations_match_models_and_reversible(
    database_url: str,
) -> None:
    url = database_url
    await asyncio.to_thread(migrate, url)
    await asyncio.to_thread(migrate, url)  # Restart is idempotent.
    engine, _ = build_engine(url)
    async with engine.connect() as connection:
        differences = await connection.run_sync(
            lambda conn: compare_metadata(
                MigrationContext.configure(conn), Base.metadata
            )
        )
    assert differences == []
    await engine.dispose()
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["explicit_url"] = True
    await asyncio.to_thread(command.downgrade, config, "base")
    engine, _ = build_engine(url)
    async with engine.connect() as connection:
        tables = await connection.run_sync(
            lambda conn: inspect_database(conn).get_table_names()
        )
    assert tables == ["alembic_version"]
    await engine.dispose()


async def test_redis_rate_limit_and_expiry() -> None:
    redis = fakeredis.aioredis.FakeRedis()
    limiter = LoginLimiter(1, 60, redis)
    await limiter.check("127.0.0.1")
    keys = await redis.keys("library:login:*")
    assert len(keys) == 1 and 0 < await redis.ttl(keys[0]) <= 60
    with pytest.raises(RateLimited) as error:
        await limiter.check("127.0.0.1")
    assert error.value.retry_after == 60
    await redis.delete(keys[0])
    await limiter.check("127.0.0.1")
    redis.eval = AsyncMock(side_effect=ConnectionError("offline"))
    with pytest.raises(Unavailable, match="Login limiter unavailable"):
        await limiter.check("127.0.0.1")
    await redis.aclose()


async def test_local_limiter_window() -> None:
    limiter = LoginLimiter(1, 60)
    with patch("app.infra.redis.rate_limit.time.monotonic", return_value=100):
        await limiter.check("client")
        with pytest.raises(RateLimited):
            await limiter.check("client")
    with patch("app.infra.redis.rate_limit.time.monotonic", return_value=161):
        await limiter.check("client")
        assert len(limiter.entries) == 1


async def test_redis_lifespan(database_url: str) -> None:
    redis = fakeredis.aioredis.FakeRedis()
    settings = Settings(
        _env_file=None,
        jwt_secret="test-secret-for-redis-lifecycle-12345",
        database_url=database_url,
        redis_url="redis://localhost:6379/0",
    )
    with patch("app.api.di.application.Redis.from_url", return_value=redis):
        app = create_app(settings)
        async with app.router.lifespan_context(app):
            await app.state.limiter.check("client")
            assert await redis.ping()


def test_secret_required() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret="short")
