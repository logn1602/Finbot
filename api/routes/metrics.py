"""
Observability endpoints — live metrics snapshot and recent request logs.

Both endpoints are unauthenticated by design so they can be hit by
health-check probes and monitoring dashboards without a JWT.
Guard with network-level controls (e.g. internal-only load balancer)
in production.
"""

from fastapi import APIRouter, Query

from api.schemas.common import APIResponse
from observability import MetricsCollector
from observability.store import LogStore

router = APIRouter(prefix="/api/v1/observability", tags=["Observability"])


@router.get("/metrics", response_model=APIResponse)
async def get_metrics():
    """Return a live snapshot of counters and latency percentiles."""
    snapshot = MetricsCollector().snapshot()
    return APIResponse(success=True, data=snapshot)


@router.get("/logs", response_model=APIResponse)
async def get_recent_logs(
    limit: int = Query(default=50, ge=1, le=500),
    request_id: str | None = Query(default=None),
    intent: str | None = Query(default=None),
    since: str | None = Query(default=None, description="ISO 8601 timestamp filter"),
):
    """Return recent request log entries from the JSONL store."""
    store = LogStore()
    entries = store.query(limit=limit, request_id=request_id, intent=intent, since=since)
    return APIResponse(success=True, data={"count": len(entries), "entries": entries})
