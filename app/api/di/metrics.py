"""Prometheus lifecycle and request dependency."""

from fastapi import FastAPI, Request

from app.api.utils.metrics import MetricsMiddleware
from app.infra.metrics import ApplicationMetrics


def setup_metrics(app: FastAPI) -> None:
    metrics = ApplicationMetrics()
    app.state.metrics = metrics
    app.add_middleware(MetricsMiddleware, metrics=metrics)


def get_metrics(request: Request) -> ApplicationMetrics:
    return request.app.state.metrics
