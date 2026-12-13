"""Application-scoped database engine and Redis resource lifecycle."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from app.infra.database.session import build_engine, migrate
from app.infra.redis.rate_limit import LoginLimiter


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = app.state.settings
    if settings.auto_migrate:
        await asyncio.to_thread(migrate, settings.database_url)
    engine, sessions = build_engine(settings.database_url)
    redis = Redis.from_url(settings.redis_url) if settings.redis_url else None
    app.state.sessions = sessions
    app.state.limiter = LoginLimiter(
        settings.login_limit, settings.login_window_seconds, redis
    )
    try:
        if redis is not None:
            await redis.ping()
        yield
    finally:
        if redis is not None:
            await redis.aclose()
        await engine.dispose()
