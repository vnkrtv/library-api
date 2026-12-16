"""HTTP metrics: label cardinality, error paths and independent registries."""

import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI, Response
from httpx import ASGITransport, AsyncClient
from prometheus_client.parser import text_string_to_metric_families
from starlette.types import Message, Receive, Scope, Send

from app.api.utils.metrics import MetricsMiddleware
from app.core.config import Settings
from app.infra.metrics import ApplicationMetrics
from app.main import create_app


@pytest.fixture
def metrics_app() -> FastAPI:
    app = create_app(
        Settings(
            _env_file=None,
            jwt_secret="metrics-test-secret-not-for-deployment",
        )
    )

    @app.get("/probe/{item_id}")
    async def probe(item_id: int, code: int = 200) -> Response:
        return Response(status_code=code)

    return app


@pytest.fixture
async def metrics_client(metrics_app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=metrics_app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        yield client


@pytest.mark.parametrize("code", [200, 401, 422, 429, 503])
async def test_http_status_and_duration(
    metrics_app: FastAPI,
    metrics_client: AsyncClient,
    code: int,
) -> None:
    assert (
        await metrics_client.get(f"/probe/1?code={code}")
    ).status_code == code
    registry = metrics_app.state.metrics.registry
    labels = {
        "method": "GET",
        "route": "/probe/{item_id}",
        "status_code": str(code),
    }
    assert (
        registry.get_sample_value("library_http_requests_total", labels) == 1
    )
    assert (
        registry.get_sample_value(
            "library_http_request_duration_seconds_count", labels
        )
        == 1
    )
    assert (
        registry.get_sample_value(
            "library_http_request_duration_seconds_sum", labels
        )
        >= 0
    )
    assert (
        registry.get_sample_value(
            "library_http_request_duration_seconds_bucket",
            {**labels, "le": "+Inf"},
        )
        == 1
    )
    assert registry.get_sample_value("library_http_requests_in_progress") == 0


async def test_scrape_and_bounded_labels(
    metrics_app: FastAPI,
    metrics_client: AsyncClient,
) -> None:
    for path in (
        "/probe/101?secret=hidden",
        "/probe/202",
        "/missing-one",
        "/missing-two",
    ):
        await metrics_client.get(path)
    await metrics_client.request("CUSTOM", "/missing-three")
    for _ in range(2):
        response = await metrics_client.get("/metrics")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/plain")
        families = {
            family.name
            for family in text_string_to_metric_families(response.text)
        }
        assert {
            "process_cpu_seconds",
            "process_resident_memory_bytes",
            "python_info",
            "python_gc_collections",
        } <= families
        assert "hidden" not in response.text
        assert "/probe/101" not in response.text
        assert "/missing-one" not in response.text
        assert 'route="/metrics"' not in response.text
    registry = metrics_app.state.metrics.registry
    assert (
        registry.get_sample_value(
            "library_http_requests_total",
            {
                "method": "GET",
                "route": "/probe/{item_id}",
                "status_code": "200",
            },
        )
        == 2
    )
    assert (
        registry.get_sample_value(
            "library_http_requests_total",
            {"method": "GET", "route": "unmatched", "status_code": "404"},
        )
        == 2
    )
    assert (
        registry.get_sample_value(
            "library_http_requests_total",
            {"method": "OTHER", "route": "unmatched", "status_code": "404"},
        )
        == 1
    )
    assert registry.get_sample_value("library_http_requests_in_progress") == 0


async def test_unhandled_error_is_counted(
    metrics_app: FastAPI,
    metrics_client: AsyncClient,
) -> None:
    @metrics_app.get("/failure")
    async def failure() -> None:
        raise RuntimeError("Unexpected failure")

    assert (await metrics_client.get("/failure")).status_code == 500
    registry = metrics_app.state.metrics.registry
    assert (
        registry.get_sample_value(
            "library_http_requests_total",
            {"method": "GET", "route": "/failure", "status_code": "500"},
        )
        == 1
    )
    assert registry.get_sample_value("library_http_requests_in_progress") == 0


@pytest.mark.parametrize("cancel", [False, True])
async def test_in_progress_gauge_is_restored(
    metrics_app: FastAPI,
    metrics_client: AsyncClient,
    cancel: bool,
) -> None:
    started = asyncio.Event()
    release = asyncio.Event()

    @metrics_app.get("/waiting")
    async def waiting() -> Response:
        started.set()
        await release.wait()
        return Response(status_code=204)

    request = asyncio.create_task(metrics_client.get("/waiting"))
    try:
        await asyncio.wait_for(started.wait(), timeout=5)
        registry = metrics_app.state.metrics.registry
        assert (
            registry.get_sample_value("library_http_requests_in_progress") == 1
        )
        if cancel:
            request.cancel()
            with pytest.raises(asyncio.CancelledError):
                await request
        else:
            release.set()
            assert (await request).status_code == 204
        assert (
            registry.get_sample_value("library_http_requests_in_progress") == 0
        )
    finally:
        release.set()
        if not request.done():
            request.cancel()
            await asyncio.gather(request, return_exceptions=True)


async def test_registries_are_independent(metrics_client: AsyncClient) -> None:
    await metrics_client.get("/probe/1")
    other = create_app(
        Settings(
            _env_file=None,
            jwt_secret="another-metrics-secret-for-testing-only",
        )
    )
    assert (
        other.state.metrics.registry.get_sample_value(
            "library_http_requests_total",
            {
                "method": "GET",
                "route": "/probe/{item_id}",
                "status_code": "200",
            },
        )
        is None
    )


async def test_non_http_scope_is_not_measured() -> None:
    called = False

    async def application(scope: Scope, receive: Receive, send: Send) -> None:
        nonlocal called
        called = True

    async def receive() -> Message:
        return {"type": "lifespan.startup"}

    async def send(message: Message) -> None:
        pass

    metrics = ApplicationMetrics()
    middleware = MetricsMiddleware(application, metrics)
    await middleware({"type": "lifespan"}, receive, send)
    assert called
    assert (
        metrics.registry.get_sample_value("library_http_requests_in_progress")
        == 0
    )


async def test_real_api_route_uses_template(
    client: AsyncClient,
    app: FastAPI,
    catalog: dict[str, Any],
) -> None:
    book_id = catalog["book"]["id"]
    assert (await client.get(f"/api/v1/books/{book_id}")).status_code == 200
    assert (
        app.state.metrics.registry.get_sample_value(
            "library_http_requests_total",
            {
                "method": "GET",
                "route": "/api/v1/books/{book_id}",
                "status_code": "200",
            },
        )
        == 1
    )
    assert (await client.get("/metrics")).status_code == 200
