"""
Tests for the observability package: logger, metrics, tracker, store,
error tracking, request logging middleware, and guardrail fail-open.
"""

import json
import logging
import tempfile
import time
from pathlib import Path

import pytest

from observability.logger import JSONFormatter, get_logger
from observability.metrics import MetricsCollector
from observability.tracker import RequestTracker
from observability.store import LogStore
from observability.errors import track_error


# ── Fixtures ────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_metrics():
    MetricsCollector.reset()
    yield
    MetricsCollector.reset()


@pytest.fixture()
def tmp_store(tmp_path):
    return LogStore(path=tmp_path / "test.jsonl")


# ── JSONFormatter ───────────────────────────────────────────────

class TestJSONFormatter:
    def test_basic_format(self):
        fmt = JSONFormatter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="hello world", args=(), exc_info=None,
        )
        output = fmt.format(record)
        parsed = json.loads(output)
        assert parsed["level"] == "INFO"
        assert parsed["logger"] == "test"
        assert parsed["message"] == "hello world"
        assert "ts" in parsed

    def test_extra_fields(self):
        fmt = JSONFormatter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="event", args=(), exc_info=None,
        )
        record.extra_fields = {"user_id": "abc", "latency": 42.5}
        output = fmt.format(record)
        parsed = json.loads(output)
        assert parsed["user_id"] == "abc"
        assert parsed["latency"] == 42.5

    def test_exception_included(self):
        fmt = JSONFormatter()
        try:
            raise ValueError("boom")
        except ValueError:
            import sys
            record = logging.LogRecord(
                name="test", level=logging.ERROR, pathname="", lineno=0,
                msg="failed", args=(), exc_info=sys.exc_info(),
            )
        output = fmt.format(record)
        parsed = json.loads(output)
        assert "exception" in parsed
        assert "ValueError" in parsed["exception"]


class TestGetLogger:
    def test_returns_logger_with_json_handler(self):
        log = get_logger("test.unique.name")
        assert len(log.handlers) == 1
        assert isinstance(log.handlers[0].formatter, JSONFormatter)
        assert log.level == logging.INFO

    def test_idempotent(self):
        log1 = get_logger("test.idem")
        log2 = get_logger("test.idem")
        assert log1 is log2
        assert len(log1.handlers) == 1


# ── MetricsCollector ────────────────────────────────────────────

class TestMetricsCollector:
    def test_singleton(self):
        m1 = MetricsCollector()
        m2 = MetricsCollector()
        assert m1 is m2

    def test_inc_and_get(self):
        m = MetricsCollector()
        m.inc("requests")
        m.inc("requests")
        m.inc("requests", 3)
        assert m.get_counter("requests") == 5

    def test_get_counter_default_zero(self):
        m = MetricsCollector()
        assert m.get_counter("nonexistent") == 0

    def test_latency_stats_empty(self):
        m = MetricsCollector()
        stats = m.get_latency_stats("empty")
        assert stats["count"] == 0
        assert stats["mean_ms"] == 0.0

    def test_latency_stats(self):
        m = MetricsCollector()
        for v in [100, 200, 300, 400, 500]:
            m.record_latency("test", v)
        stats = m.get_latency_stats("test")
        assert stats["count"] == 5
        assert stats["mean_ms"] == 300.0
        assert stats["p50_ms"] == 300.0

    def test_bounded_deque(self):
        m = MetricsCollector()
        for i in range(1200):
            m.record_latency("bounded", float(i))
        stats = m.get_latency_stats("bounded")
        assert stats["count"] == MetricsCollector.MAX_SAMPLES

    def test_snapshot(self):
        m = MetricsCollector()
        m.inc("hits")
        m.record_latency("api", 50.0)
        snap = m.snapshot()
        assert "uptime_s" in snap
        assert snap["counters"]["hits"] == 1
        assert snap["latencies"]["api"]["count"] == 1

    def test_reset(self):
        m = MetricsCollector()
        m.inc("temp")
        MetricsCollector.reset()
        m2 = MetricsCollector()
        assert m2.get_counter("temp") == 0


# ── RequestTracker ──────────────────────────────────────────────

class TestRequestTracker:
    def test_custom_id(self):
        t = RequestTracker(request_id="abc123")
        assert t.request_id == "abc123"

    def test_auto_id(self):
        t = RequestTracker()
        assert len(t.request_id) == 12

    def test_single_stage(self):
        t = RequestTracker()
        t.start_stage("guardrails")
        time.sleep(0.05)
        t.end_stage()
        s = t.summary()
        assert len(s["stages"]) == 1
        assert s["stages"][0]["name"] == "guardrails"
        assert s["stages"][0]["duration_ms"] >= 1.0
        assert s["stages"][0]["error"] is None

    def test_stage_with_error(self):
        t = RequestTracker()
        t.start_stage("llm")
        t.end_stage(error="timeout")
        s = t.summary()
        assert s["stages"][0]["error"] == "timeout"

    def test_multiple_stages(self):
        t = RequestTracker()
        t.start_stage("a")
        t.end_stage()
        t.start_stage("b")
        t.end_stage()
        t.start_stage("c")
        t.end_stage()
        s = t.summary()
        assert [st["name"] for st in s["stages"]] == ["a", "b", "c"]

    def test_auto_close_on_new_stage(self):
        t = RequestTracker()
        t.start_stage("a")
        t.start_stage("b")
        t.end_stage()
        s = t.summary()
        assert len(s["stages"]) == 2
        assert s["stages"][0]["name"] == "a"
        assert s["stages"][1]["name"] == "b"

    def test_summary_auto_closes_current(self):
        t = RequestTracker()
        t.start_stage("open")
        s = t.summary()
        assert len(s["stages"]) == 1
        assert s["stages"][0]["name"] == "open"

    def test_end_stage_noop_when_none(self):
        t = RequestTracker()
        t.end_stage()
        s = t.summary()
        assert len(s["stages"]) == 0

    def test_metadata(self):
        t = RequestTracker()
        t.metadata["intent"] = "add_expense"
        t.metadata["mode"] = "api"
        s = t.summary()
        assert s["metadata"]["intent"] == "add_expense"

    def test_total_ms_positive(self):
        t = RequestTracker()
        time.sleep(0.05)
        assert t.total_ms >= 1.0


# ── LogStore ────────────────────────────────────────────────────

class TestLogStore:
    def test_write_and_query(self, tmp_store):
        tmp_store.write({"request_id": "r1", "total_ms": 100, "metadata": {"intent": "greeting"}})
        tmp_store.write({"request_id": "r2", "total_ms": 200, "metadata": {"intent": "add_expense"}})
        results = tmp_store.query()
        assert len(results) == 2

    def test_query_by_request_id(self, tmp_store):
        tmp_store.write({"request_id": "aaa", "metadata": {}})
        tmp_store.write({"request_id": "bbb", "metadata": {}})
        results = tmp_store.query(request_id="aaa")
        assert len(results) == 1
        assert results[0]["request_id"] == "aaa"

    def test_query_by_intent(self, tmp_store):
        tmp_store.write({"request_id": "r1", "metadata": {"intent": "greeting"}})
        tmp_store.write({"request_id": "r2", "metadata": {"intent": "add_expense"}})
        results = tmp_store.query(intent="add_expense")
        assert len(results) == 1
        assert results[0]["request_id"] == "r2"

    def test_query_limit(self, tmp_store):
        for i in range(20):
            tmp_store.write({"request_id": f"r{i}", "metadata": {}})
        results = tmp_store.query(limit=5)
        assert len(results) == 5

    def test_query_since(self, tmp_store):
        tmp_store.write({"request_id": "old", "ts": "2020-01-01T00:00:00", "metadata": {}})
        tmp_store.write({"request_id": "new", "ts": "2026-06-01T00:00:00", "metadata": {}})
        results = tmp_store.query(since="2025-01-01T00:00:00")
        assert len(results) == 1
        assert results[0]["request_id"] == "new"

    def test_ts_auto_added(self, tmp_store):
        tmp_store.write({"request_id": "auto_ts", "metadata": {}})
        results = tmp_store.query()
        assert "ts" in results[0]

    def test_empty_query(self, tmp_store):
        results = tmp_store.query()
        assert results == []

    def test_jsonl_format(self, tmp_store):
        tmp_store.write({"request_id": "fmt", "metadata": {}})
        with open(tmp_store.path) as f:
            lines = f.readlines()
        assert len(lines) == 1
        parsed = json.loads(lines[0])
        assert parsed["request_id"] == "fmt"

    def test_rotation(self, tmp_path):
        path = tmp_path / "rotate.jsonl"
        store = LogStore(path=path)
        big_entry = {"data": "x" * 500, "metadata": {}}
        # Write enough to exceed a tiny threshold
        import observability.store as store_mod
        original = store_mod._MAX_FILE_BYTES
        store_mod._MAX_FILE_BYTES = 100
        try:
            for i in range(5):
                store.write({**big_entry, "request_id": f"r{i}"})
            rotated = list(tmp_path.glob("rotate.*.jsonl"))
            assert len(rotated) >= 1
        finally:
            store_mod._MAX_FILE_BYTES = original


# ── track_error ─────────────────────────────────────────────────

class TestTrackError:
    def test_increments_counters(self):
        m = MetricsCollector()
        track_error("db_write", RuntimeError("connection lost"), request_id="r1")
        assert m.get_counter("errors_total") == 1
        assert m.get_counter("errors_db_write") == 1

    def test_ends_tracker_stage(self):
        t = RequestTracker()
        t.start_stage("db_write")
        track_error("db_write", ValueError("bad data"), tracker=t)
        s = t.summary()
        assert len(s["stages"]) == 1
        assert "ValueError" in s["stages"][0]["error"]

    def test_works_without_tracker(self):
        track_error("guardrails", RuntimeError("crash"))
        m = MetricsCollector()
        assert m.get_counter("errors_total") == 1


# ── Guardrail fail-open ─────────────────────────────────────────

class TestGuardrailFailOpen:
    def test_crash_lets_message_through(self):
        from guardrails.pipeline import GuardrailPipeline
        gp = GuardrailPipeline()
        gp.rate_limiter.check_rate = lambda sid: (_ for _ in ()).throw(
            RuntimeError("db down")
        )
        result = gp.check_input("hello")
        assert result.passed is True
        assert result.sanitized_message == "hello"
        assert "guardrail_error" in result.details

    def test_crash_increments_error_counter(self):
        from guardrails.pipeline import GuardrailPipeline
        gp = GuardrailPipeline()
        gp.rate_limiter.check_rate = lambda sid: (_ for _ in ()).throw(
            RuntimeError("explode")
        )
        gp.check_input("test")
        m = MetricsCollector()
        assert m.get_counter("errors_total") >= 1
        assert m.get_counter("errors_guardrails") >= 1


# ── Middleware ──────────────────────────────────────────────────

class TestRequestLoggingMiddleware:
    def test_logs_http_request(self):
        from fastapi.testclient import TestClient
        from api.main import app
        client = TestClient(app)
        client.get("/api/v1/observability/metrics")
        m = MetricsCollector()
        assert m.get_counter("http_requests") >= 1

    def test_skips_health(self):
        from fastapi.testclient import TestClient
        from api.main import app
        m = MetricsCollector()
        before = m.get_counter("http_requests")
        client = TestClient(app)
        client.get("/health")
        assert m.get_counter("http_requests") == before

    def test_tracks_4xx(self):
        from fastapi.testclient import TestClient
        from api.main import app
        client = TestClient(app)
        client.get("/api/v1/nonexistent-route")
        m = MetricsCollector()
        assert m.get_counter("http_4xx") >= 1

    def test_records_http_latency(self):
        from fastapi.testclient import TestClient
        from api.main import app
        client = TestClient(app)
        client.get("/api/v1/observability/metrics")
        m = MetricsCollector()
        stats = m.get_latency_stats("http")
        assert stats["count"] >= 1


# ── Metrics and logs endpoints ──────────────────────────────────

ADMIN_TOKEN = "test-admin-token"
ADMIN_ROUTES = ["/api/v1/observability/metrics", "/api/v1/observability/logs"]


@pytest.fixture
def admin_env(monkeypatch):
    """The API with FINBOT_ADMIN_TOKEN set. Settings are read again on each request, without .env."""
    from api.config import Settings, get_settings
    from api.main import app
    monkeypatch.setenv("FINBOT_ADMIN_TOKEN", ADMIN_TOKEN)
    monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: Settings(_env_file=None))
    return monkeypatch


@pytest.fixture
def api(admin_env):
    from fastapi.testclient import TestClient
    from api.main import app
    return TestClient(app)


@pytest.mark.parametrize("route", ADMIN_ROUTES)
class TestAdminToken:
    def test_no_token_is_refused(self, api, route):
        r = api.get(route)
        assert r.status_code == 403
        assert "data" not in r.json()

    @pytest.mark.parametrize("token", ["wrong", ADMIN_TOKEN + "x", ADMIN_TOKEN[:-1], "", "é".encode()])
    def test_wrong_token_is_refused(self, api, route, token):
        assert api.get(route, headers={"X-Admin-Token": token}).status_code == 403

    def test_token_in_the_url_is_refused(self, api, route):
        assert api.get(route, params={"x-admin-token": ADMIN_TOKEN, "x_admin_token": ADMIN_TOKEN}).status_code == 403

    @pytest.mark.parametrize("token", [ADMIN_TOKEN, "", None])
    def test_everyone_is_refused_when_the_env_var_is_unset(self, api, admin_env, route, token):
        admin_env.delenv("FINBOT_ADMIN_TOKEN")
        headers = {} if token is None else {"X-Admin-Token": token}
        assert api.get(route, headers=headers).status_code == 403

    @pytest.mark.parametrize("blank", ["", "  "])
    def test_blank_env_var_counts_as_unset(self, api, admin_env, route, blank):
        admin_env.setenv("FINBOT_ADMIN_TOKEN", blank)
        assert api.get(route, headers={"X-Admin-Token": blank}).status_code == 403

    def test_correct_token_is_accepted(self, api, route):
        r = api.get(route, headers={"X-Admin-Token": ADMIN_TOKEN})
        assert r.status_code == 200
        assert r.json()["success"] is True

    def test_route_is_not_in_the_docs(self, api, route):
        assert route not in api.get("/openapi.json").json()["paths"]


class TestMetricsEndpoint:
    def test_returns_snapshot(self, api):
        m = MetricsCollector()
        m.inc("test_counter")
        r = api.get("/api/v1/observability/metrics", headers={"X-Admin-Token": ADMIN_TOKEN})
        assert r.status_code == 200
        data = r.json()["data"]
        assert "uptime_s" in data
        assert "counters" in data
        assert "latencies" in data

    def test_logs_endpoint_returns_entries(self, api):
        r = api.get("/api/v1/observability/logs?limit=5", headers={"X-Admin-Token": ADMIN_TOKEN})
        assert r.status_code == 200
        data = r.json()["data"]
        assert "count" in data
        assert "entries" in data
