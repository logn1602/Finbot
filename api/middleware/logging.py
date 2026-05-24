"""
Request logging middleware — logs every HTTP request/response cycle.

Captures method, path, status code, and latency. Skips /health to
avoid noisy liveness-probe entries. Increments HTTP-level counters
in MetricsCollector.
"""

import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from observability.logger import get_logger
from observability.metrics import MetricsCollector

logger = get_logger("api.requests")

_SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in _SKIP_PATHS:
            return await call_next(request)

        t0 = time.perf_counter()
        method = request.method
        path = request.url.path

        try:
            response = await call_next(request)
        except Exception:
            metrics = MetricsCollector()
            metrics.inc("http_5xx")
            latency_ms = (time.perf_counter() - t0) * 1000
            logger.error(
                "request failed",
                extra={"extra_fields": {
                    "method": method,
                    "path": path,
                    "status": 500,
                    "latency_ms": round(latency_ms, 1),
                }},
            )
            raise

        latency_ms = (time.perf_counter() - t0) * 1000
        status = response.status_code
        metrics = MetricsCollector()
        metrics.inc("http_requests")
        metrics.record_latency("http", latency_ms)

        if status >= 500:
            metrics.inc("http_5xx")
        elif status >= 400:
            metrics.inc("http_4xx")

        logger.info(
            "request completed",
            extra={"extra_fields": {
                "method": method,
                "path": path,
                "status": status,
                "latency_ms": round(latency_ms, 1),
            }},
        )

        return response
