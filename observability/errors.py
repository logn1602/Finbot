"""
Fail-open error tracking — logs structured errors and increments counters.

Every pipeline stage should use track_error() in its except block so errors
are visible in the monitoring dashboard without crashing the request.
"""

from observability.logger import get_logger
from observability.metrics import MetricsCollector

logger = get_logger("observability.errors")


def track_error(stage: str, error: Exception, request_id: str = "",
                tracker=None) -> None:
    metrics = MetricsCollector()
    metrics.inc("errors_total")
    metrics.inc(f"errors_{stage}")

    logger.error(
        "stage failed",
        extra={"extra_fields": {
            "stage": stage,
            "error_type": type(error).__name__,
            "error": str(error)[:200],
            "request_id": request_id,
        }},
    )

    if tracker:
        tracker.end_stage(error=f"{type(error).__name__}: {str(error)[:100]}")
