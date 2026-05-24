import time
import uuid
from dataclasses import dataclass, field

from observability.logger import get_logger

logger = get_logger("observability.tracker")

_store = None


def _get_store():
    global _store
    if _store is None:
        import os
        from observability.store import LogStore
        table = os.getenv("FINBOT_LOG_TABLE")
        _store = LogStore(supabase_table=table)
    return _store


@dataclass
class StageRecord:
    name: str
    start: float
    end: float | None = None
    error: str | None = None

    @property
    def duration_ms(self) -> float:
        if self.end is None:
            return 0.0
        return (self.end - self.start) * 1000


class RequestTracker:
    def __init__(self, request_id: str | None = None):
        self.request_id: str = request_id or uuid.uuid4().hex[:12]
        self.created_at: float = time.monotonic()
        self.stages: list[StageRecord] = []
        self._current: StageRecord | None = None
        self.metadata: dict = {}

    def start_stage(self, name: str) -> "RequestTracker":
        if self._current is not None:
            self._current.end = time.monotonic()
            self.stages.append(self._current)
        self._current = StageRecord(name=name, start=time.monotonic())
        return self

    def end_stage(self, error: str | None = None) -> "RequestTracker":
        if self._current is not None:
            self._current.end = time.monotonic()
            self._current.error = error
            self.stages.append(self._current)
            self._current = None
        return self

    @property
    def total_ms(self) -> float:
        return (time.monotonic() - self.created_at) * 1000

    def summary(self) -> dict:
        if self._current is not None:
            self.end_stage()
        return {
            "request_id": self.request_id,
            "total_ms": round(self.total_ms, 2),
            "stages": [
                {
                    "name": s.name,
                    "duration_ms": round(s.duration_ms, 2),
                    "error": s.error,
                }
                for s in self.stages
            ],
            "metadata": self.metadata,
        }

    def log_summary(self) -> None:
        s = self.summary()
        logger.info(
            "request completed",
            extra={"extra_fields": s},
        )
        try:
            _get_store().write(s)
        except Exception:
            pass
