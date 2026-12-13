"""Application factory keeps settings, sessions and Redis test-isolated."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy import text

from app.api import auth, books, catalog, favorites, recommendations, reviews
from app.core.config import Settings
from app.db.session import build_engine, migrate
from app.services.rate_limit import LoginLimiter


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        if settings.auto_migrate:
            await asyncio.to_thread(migrate, settings.database_url)
        engine, sessions = build_engine(settings.database_url)
        redis = (
            Redis.from_url(settings.redis_url) if settings.redis_url else None
        )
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

    app = FastAPI(title="Library API", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        # Pydantic's raw errors can include the submitted password/token.
        errors = [
            {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": errors})

    @app.get("/health", tags=["Operations"])
    async def health(request: Request):
        async with request.app.state.sessions() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "ok"}

    for router in (
        auth.router,
        catalog.router,
        books.router,
        favorites.router,
        reviews.router,
        recommendations.router,
    ):
        app.include_router(router, prefix="/api/v1")
    return app
