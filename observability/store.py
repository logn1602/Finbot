import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from observability.logger import get_logger

logger = get_logger("observability.store")

_LOGS_DIR = Path(os.getenv("FINBOT_LOG_DIR", "logs"))
_DEFAULT_FILE = _LOGS_DIR / "finbot.jsonl"
_MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB


class LogStore:
    def __init__(self, path: Path | str | None = None, supabase_table: str | None = None):
        self.path = Path(path) if path else _DEFAULT_FILE
        self.supabase_table = supabase_table
        self._lock = threading.Lock()
        self._ensure_dir()

    def _ensure_dir(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    def write(self, entry: dict) -> None:
        entry.setdefault("ts", datetime.now(timezone.utc).isoformat())
        self._write_jsonl(entry)
        if self.supabase_table:
            self._write_supabase(entry)

    def _write_jsonl(self, entry: dict) -> None:
        try:
            line = json.dumps(entry, default=str) + "\n"
            with self._lock:
                self._maybe_rotate()
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line)
        except OSError as e:
            logger.warning("failed to write log entry", extra={"extra_fields": {"error": str(e)}})

    def _maybe_rotate(self) -> None:
        try:
            if self.path.exists() and self.path.stat().st_size > _MAX_FILE_BYTES:
                rotated = self.path.with_suffix(
                    f".{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.jsonl"
                )
                self.path.rename(rotated)
        except OSError:
            pass

    def _write_supabase(self, entry: dict) -> None:
        try:
            from auth.auth import get_supabase
            sb = get_supabase()
            sb.table(self.supabase_table).insert({
                "ts": entry.get("ts"),
                "request_id": entry.get("request_id", ""),
                "total_ms": entry.get("total_ms", 0),
                "intent": entry.get("metadata", {}).get("intent", ""),
                "mode": entry.get("metadata", {}).get("mode", ""),
                "stages": json.dumps(entry.get("stages", []), default=str),
                "metadata": json.dumps(entry.get("metadata", {}), default=str),
                "error": entry.get("metadata", {}).get("blocked_reason"),
            }).execute()
        except Exception as e:
            logger.warning("supabase log write failed", extra={"extra_fields": {"error": str(e)}})

    def query(self, limit: int = 100, request_id: str | None = None,
              intent: str | None = None, since: str | None = None) -> list[dict]:
        results = []
        try:
            if not self.path.exists():
                return results
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if request_id and entry.get("request_id") != request_id:
                        continue
                    if intent and entry.get("metadata", {}).get("intent") != intent:
                        continue
                    if since and entry.get("ts", "") < since:
                        continue
                    results.append(entry)
        except OSError:
            pass
        return results[-limit:]

    def flush(self) -> None:
        pass
