"""Assemble HTTP routers without importing persistence or business logic."""

from fastapi import APIRouter

from app.api.v1.controllers import (
    auth,
    authors,
    books,
    categories,
    favorites,
    health,
    metrics,
    recommendations,
    reviews,
)

router = APIRouter()
router.include_router(health.router)
router.include_router(metrics.router)
for resource in (
    auth,
    authors,
    categories,
    books,
    favorites,
    reviews,
    recommendations,
):
    router.include_router(resource.router, prefix="/api/v1")
