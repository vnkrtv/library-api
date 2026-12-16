"""Prometheus pull endpoint; collection does not query application storage."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.api.di.metrics import get_metrics
from app.infra.metrics import ApplicationMetrics

router = APIRouter(tags=["Operations"])


@router.get("/metrics", response_class=Response, include_in_schema=False)
async def metrics(
    collector: Annotated[ApplicationMetrics, Depends(get_metrics)],
) -> Response:
    content = await asyncio.to_thread(generate_latest, collector.registry)
    return Response(content, headers={"Content-Type": CONTENT_TYPE_LATEST})
