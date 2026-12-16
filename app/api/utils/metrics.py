"""ASGI instrumentation without buffering request or response bodies."""

from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.infra.metrics import ApplicationMetrics

METHODS = frozenset(
    {
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "HEAD",
        "OPTIONS",
        "TRACE",
        "CONNECT",
    }
)


class MetricsMiddleware:
    def __init__(self, app: ASGIApp, metrics: ApplicationMetrics) -> None:
        self.app: ASGIApp = app
        self.metrics: ApplicationMetrics = metrics

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        if scope["type"] != "http" or scope["path"] in {
            "/metrics",
            "/metrics/",
        }:
            await self.app(scope, receive, send)
            return

        method = scope["method"] if scope["method"] in METHODS else "OTHER"
        status_code = 500
        started = perf_counter()
        self.metrics.in_progress.inc()

        async def send_response(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_response)
        finally:
            self.metrics.in_progress.dec()
            # Resolve the route template; never label with raw URLs.
            # FastAPI 0.162 keeps included prefixes in its effective context.
            context = scope.get("fastapi", {}).get("effective_route_context")
            route = getattr(context, "path_format", None) or getattr(
                scope.get("route"), "path", "unmatched"
            )
            labels = (method, route, str(status_code))
            self.metrics.requests.labels(*labels).inc()
            self.metrics.duration.labels(*labels).observe(
                perf_counter() - started
            )
