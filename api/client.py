"""
FinBotAPIClient — HTTP client for Streamlit to call the FastAPI backend.

Used in API mode (FINBOT_API_URL is set). In standalone mode
(FINBOT_API_URL not set), Streamlit calls modules directly.

Also provides TrackerProxy and AnalyzerProxy so that dashboard/ui.py's
render_historical_dashboard(tracker, analyzer) works unchanged.
"""

import base64

import httpx


class FinBotAPIClient:
    """Thin HTTP wrapper around the FinBot FastAPI endpoints."""

    def __init__(self, base_url: str, token: str, timezone: str = "UTC"):
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "X-Timezone": timezone,
        }
        self._http = httpx.Client(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        )
        # Per-rerun cache for historical data (avoids duplicate API calls
        # when both TrackerProxy and AnalyzerProxy need the same data)
        self._hist_cache: dict[int, dict] = {}

    # ── helpers ───────────────────────────────────────────────

    def _unwrap(self, resp: httpx.Response) -> dict:
        """Extract the data field from an APIResponse or raise on error."""
        resp.raise_for_status()
        body = resp.json()
        if not body.get("success"):
            raise Exception(body.get("error", "API call failed"))
        return body.get("data")

    # ── chat ─────────────────────────────────────────────────

    def chat(self, message: str, language: str = None) -> dict:
        """POST /api/v1/chat — full pipeline."""
        payload = {"message": message}
        if language:
            payload["language"] = language
        resp = self._http.post("/api/v1/chat", json=payload)
        return self._unwrap(resp)

    # ── expenses ─────────────────────────────────────────────

    def undo_last_expense(self) -> dict | None:
        """DELETE /api/v1/expenses/last."""
        resp = self._http.delete("/api/v1/expenses/last")
        body = resp.json()
        if not body.get("success"):
            return None
        return body.get("data")

    # ── voice ────────────────────────────────────────────────

    def transcribe(self, audio_bytes: bytes) -> dict:
        """POST /api/v1/voice/transcribe — returns {text, language}."""
        resp = self._http.post(
            "/api/v1/voice/transcribe",
            files={"file": ("audio.wav", audio_bytes, "audio/wav")},
        )
        data = self._unwrap(resp)
        return {"text": data["text"], "language": data["detected_language"]}

    def synthesize(self, text: str, language: str = "en") -> tuple[str, float]:
        """POST /api/v1/voice/synthesize — returns (file_path, latency_ms)."""
        resp = self._http.post(
            "/api/v1/voice/synthesize",
            json={"text": text, "language": language},
        )
        data = self._unwrap(resp)
        audio_bytes = base64.b64decode(data["audio_base64"])
        path = "response.mp3"
        with open(path, "wb") as f:
            f.write(audio_bytes)
        return path, data["latency_ms"]

    # ── dashboard ────────────────────────────────────────────

    def get_dashboard_current(self) -> dict:
        """GET /api/v1/dashboard/current."""
        resp = self._http.get("/api/v1/dashboard/current")
        return self._unwrap(resp)

    def get_dashboard_historical(self, months: int = 6) -> dict:
        """GET /api/v1/dashboard/historical — cached per months value."""
        if months not in self._hist_cache:
            resp = self._http.get(
                "/api/v1/dashboard/historical",
                params={"months": months},
            )
            self._hist_cache[months] = self._unwrap(resp)
        return self._hist_cache[months]

    def get_category_drilldown(self, category: str, months: int = 6) -> dict:
        """GET /api/v1/dashboard/category/{category}."""
        resp = self._http.get(
            f"/api/v1/dashboard/category/{category}",
            params={"months": months},
        )
        return self._unwrap(resp)

    def get_budgets(self) -> dict:
        """GET /api/v1/budgets — returns {category: limit} dict."""
        resp = self._http.get("/api/v1/budgets")
        data = self._unwrap(resp)
        return {b["category"]: b["budget"] for b in data["categories"]}

    # ── proxies for dashboard/ui.py compatibility ────────────

    def tracker_proxy(self) -> "TrackerProxy":
        return TrackerProxy(self)

    def analyzer_proxy(self) -> "AnalyzerProxy":
        return AnalyzerProxy(self)


class TrackerProxy:
    """Implements ExpenseTracker's read methods via API calls.

    Used so render_historical_dashboard(tracker, analyzer) works unchanged
    in API mode — just pass TrackerProxy instead of ExpenseTracker.
    """

    def __init__(self, client: FinBotAPIClient):
        self._client = client

    def get_monthly_summary(self, months_back: int = 6) -> list[dict]:
        return self._client.get_dashboard_historical(months_back)["monthly_summary"]

    def get_spending_trend(self, days: int = 90) -> list[dict]:
        months = max(3, days // 30)
        return self._client.get_dashboard_historical(months)["daily_trend"]

    def get_monthly_breakdown_by_category(self, months_back: int = 6) -> list[dict]:
        return self._client.get_dashboard_historical(months_back)["category_breakdown"]

    def get_category_trend(self, category: str, months_back: int = 6) -> list[dict]:
        data = self._client.get_category_drilldown(category, months=months_back)
        return [{"month": m["month"], "total": m["total"]} for m in data["monthly_totals"]]


class AnalyzerProxy:
    """Implements BudgetAnalyzer's read methods via API calls."""

    def __init__(self, client: FinBotAPIClient):
        self._client = client

    def get_budgets(self) -> dict:
        return self._client.get_budgets()

    def get_historical_budget_performance(self, months_back: int = 6) -> list[dict]:
        return self._client.get_dashboard_historical(months_back)["budget_performance"]
