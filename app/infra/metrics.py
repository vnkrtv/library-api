"""Per-application Prometheus registry and bounded HTTP metric families."""

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    GCCollector,
    Histogram,
    PlatformCollector,
    ProcessCollector,
)


class ApplicationMetrics:
    def __init__(self) -> None:
        self.registry: CollectorRegistry = CollectorRegistry()
        labels = ("method", "route", "status_code")
        self.requests: Counter = Counter(
            "library_http_requests_total",
            "Completed HTTP requests, excluding the metrics endpoint.",
            labels,
            registry=self.registry,
        )
        self.duration: Histogram = Histogram(
            "library_http_request_duration_seconds",
            "HTTP handling time in seconds, including response streaming.",
            labels,
            buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
            registry=self.registry,
        )
        self.in_progress: Gauge = Gauge(
            "library_http_requests_in_progress",
            "HTTP requests currently being handled, excluding metrics.",
            registry=self.registry,
        )
        ProcessCollector(registry=self.registry)
        PlatformCollector(registry=self.registry)
        GCCollector(registry=self.registry)
