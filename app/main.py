"""Application factory: configuration, lifecycle, errors and routes only."""

from fastapi import FastAPI

from app.api.di.application import lifespan
from app.api.di.metrics import setup_metrics
from app.api.router import router
from app.api.utils.exception_handlers import setup_exception_handlers
from app.core.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="Library API", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings or Settings()
    setup_metrics(app)
    setup_exception_handlers(app)
    app.include_router(router)
    return app
