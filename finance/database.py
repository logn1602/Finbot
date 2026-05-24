from contextvars import ContextVar
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from auth.auth import get_authenticated_client

CATEGORIES = [
    "food", "transport", "entertainment", "shopping",
    "bills", "health", "education", "other"
]

# Context variables for FastAPI per-request state.
# When set, these take priority over Streamlit session_state.
_ctx_access_token: ContextVar[str] = ContextVar("_ctx_access_token")
_ctx_user_id: ContextVar[str] = ContextVar("_ctx_user_id")
_ctx_timezone: ContextVar[str] = ContextVar("_ctx_timezone", default="UTC")


def set_request_context(access_token: str, user_id: str, timezone: str = "UTC"):
    """Set per-request context for the FastAPI path."""
    _ctx_access_token.set(access_token)
    _ctx_user_id.set(user_id)
    _ctx_timezone.set(timezone)


def get_db():
    try:
        token = _ctx_access_token.get()
    except LookupError:
        import streamlit as st
        token = st.session_state.access_token
    return get_authenticated_client(token)


def get_uid():
    try:
        return _ctx_user_id.get()
    except LookupError:
        import streamlit as st
        return st.session_state.user_id


def now_local():
    """Returns current datetime in user's browser timezone."""
    try:
        tz = _ctx_timezone.get()
    except LookupError:
        import streamlit as st
        tz = st.session_state.get("user_timezone", "UTC")
    return datetime.now(ZoneInfo(tz))

def today_local():
    """Returns today's date string in user's browser timezone."""
    return now_local().strftime("%Y-%m-%d")

def month_start_local():
    """Returns the first day of the current month as a date string (YYYY-MM-DD)."""
    return now_local().replace(day=1).strftime("%Y-%m-%d")

def next_month_start_local():
    """Returns the first day of the NEXT month as a date string (YYYY-MM-DD).
    Used as an exclusive upper bound: date < next_month_start."""
    now = now_local()
    if now.month == 12:
        return datetime(now.year + 1, 1, 1).strftime("%Y-%m-%d")
    return datetime(now.year, now.month + 1, 1).strftime("%Y-%m-%d")


# ============================================================
# EXPENSE TRACKER
# ============================================================

class ExpenseTracker:

    def add_expense(self, amount: float, category: str,
                    description: str = "", date: str = None):
        if category not in CATEGORIES:
            category = "other"
        db = get_db()
        db.table("expenses").insert({
            "user_id": get_uid(),
            "amount": amount,
            "category": category.lower(),
            "description": description,
            "date": date or today_local()
        }).execute()
        return {
            "amount": amount,
            "category": category,
            "description": description,
            "date": date or today_local(),
            "status": "recorded"
        }

    def get_today_expenses(self):
        today = today_local()
        db = get_db()
        rows = (db.table("expenses")
                  .select("*")
                  .eq("user_id", get_uid())
                  .eq("date", today)
                  .order("created_at", desc=True)
                  .execute().data)
        return rows

    def get_expenses(self, start_date: str = None, end_date: str = None):
        """Get expenses filtered by date range."""
        db = get_db()
        q = db.table("expenses").select("*").eq("user_id", get_uid())
        if start_date:
            q = q.gte("date", start_date)
        if end_date:
            q = q.lte("date", end_date)
        return q.order("date", desc=True).execute().data

    def get_current_month_expenses(self):
        """Get all expenses for the current calendar month only.
        Uses strict boundaries: >= first day of month AND < first day of next month."""
        db = get_db()
        rows = (db.table("expenses")
                  .select("*")
                  .eq("user_id", get_uid())
                  .gte("date", month_start_local())
                  .lt("date", next_month_start_local())
                  .order("date", desc=True)
                  .execute().data)
        return rows

    def get_expenses_by_period(self, days=30):
        """Rolling N-day window. Use ONLY for trend charts, NOT for budget/month metrics."""
        start_date = (now_local() - timedelta(days=days)).strftime("%Y-%m-%d")
        db = get_db()
        rows = (db.table("expenses")
                  .select("*")
                  .eq("user_id", get_uid())
                  .gte("date", start_date)
                  .order("date", desc=True)
                  .execute().data)
        return rows

    def get_category_totals(self):
        """Category spending totals for the current calendar month only."""
        rows = self.get_current_month_expenses()
        totals = {}
        for r in rows:
            cat = r["category"]
            if cat not in totals:
                totals[cat] = {"total": 0, "count": 0}
            totals[cat]["total"] += r["amount"]
            totals[cat]["count"] += 1
        return totals

    def get_daily_totals(self, days=7):
        """Rolling N-day daily totals. Used for sparkline trend charts."""
        start_date = (now_local() - timedelta(days=days)).strftime("%Y-%m-%d")
        db = get_db()
        rows = (db.table("expenses")
                  .select("date, amount")
                  .eq("user_id", get_uid())
                  .gte("date", start_date)
                  .execute().data)
        daily = {}
        for r in rows:
            d = str(r["date"])
            daily[d] = daily.get(d, 0) + r["amount"]
        return [{"date": d, "total": t} for d, t in sorted(daily.items())]

    def get_total_spent_this_month(self):
        """Total spending for the current calendar month only."""
        rows = self.get_current_month_expenses()
        return sum(r["amount"] for r in rows)

    def get_total_spent(self, days=None):
        """Backward-compatible wrapper.
        With no args (or days=None): returns current calendar month total.
        With days=N: returns rolling N-day total (for trend use only)."""
        if days is not None:
            rows = self.get_expenses_by_period(days=days)
            return sum(r["amount"] for r in rows)
        return self.get_total_spent_this_month()

    # ── Historical query methods ──────────────────────────────

    def _month_boundaries(self, months_back: int) -> tuple[str, str]:
        """Return (start_date, end_date) covering the last N months + current month.
        start_date: first day of the month N months ago.
        end_date: first day of next month (exclusive upper bound)."""
        now = now_local()
        # Walk back months_back months
        y, m = now.year, now.month
        for _ in range(months_back):
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        start = datetime(y, m, 1).strftime("%Y-%m-%d")
        end = next_month_start_local()
        return start, end

    def get_monthly_summary(self, months_back: int = 6) -> list[dict]:
        """Monthly totals for the last N months + current month.
        Returns [{"month": "2026-04", "total": 873.00, "expense_count": 45}, ...]
        sorted chronologically."""
        start, end = self._month_boundaries(months_back)
        db = get_db()
        rows = (db.table("expenses")
                  .select("date, amount")
                  .eq("user_id", get_uid())
                  .gte("date", start)
                  .lt("date", end)
                  .execute().data)
        monthly: dict[str, dict] = {}
        for r in rows:
            key = str(r["date"])[:7]  # "YYYY-MM"
            if key not in monthly:
                monthly[key] = {"total": 0, "expense_count": 0}
            monthly[key]["total"] += r["amount"]
            monthly[key]["expense_count"] += 1
        return [
            {"month": m, "total": round(d["total"], 2), "expense_count": d["expense_count"]}
            for m, d in sorted(monthly.items())
        ]

    def get_monthly_breakdown_by_category(self, months_back: int = 6) -> list[dict]:
        """Monthly totals grouped by month AND category.
        Returns [{"month": "2026-04", "category": "food", "total": 230.00}, ...]."""
        start, end = self._month_boundaries(months_back)
        db = get_db()
        rows = (db.table("expenses")
                  .select("date, category, amount")
                  .eq("user_id", get_uid())
                  .gte("date", start)
                  .lt("date", end)
                  .execute().data)
        buckets: dict[tuple[str, str], float] = {}
        for r in rows:
            key = (str(r["date"])[:7], r["category"])
            buckets[key] = buckets.get(key, 0) + r["amount"]
        return [
            {"month": m, "category": c, "total": round(t, 2)}
            for (m, c), t in sorted(buckets.items())
        ]

    def get_month_expenses(self, year: int, month: int) -> list[dict]:
        """All expenses for a specific calendar month."""
        start = datetime(year, month, 1).strftime("%Y-%m-%d")
        if month == 12:
            end = datetime(year + 1, 1, 1).strftime("%Y-%m-%d")
        else:
            end = datetime(year, month + 1, 1).strftime("%Y-%m-%d")
        db = get_db()
        return (db.table("expenses")
                  .select("*")
                  .eq("user_id", get_uid())
                  .gte("date", start)
                  .lt("date", end)
                  .order("date", desc=True)
                  .execute().data)

    def get_spending_trend(self, days: int = 90) -> list[dict]:
        """Daily totals for the last N days.
        Returns [{"date": "2026-05-01", "total": 45.00}, ...] sorted by date."""
        start_date = (now_local() - timedelta(days=days)).strftime("%Y-%m-%d")
        db = get_db()
        rows = (db.table("expenses")
                  .select("date, amount")
                  .eq("user_id", get_uid())
                  .gte("date", start_date)
                  .execute().data)
        daily: dict[str, float] = {}
        for r in rows:
            d = str(r["date"])
            daily[d] = daily.get(d, 0) + r["amount"]
        return [{"date": d, "total": round(t, 2)} for d, t in sorted(daily.items())]

    def get_category_trend(self, category: str, months_back: int = 6) -> list[dict]:
        """Monthly totals for a specific category over time.
        Returns [{"month": "2026-04", "total": 150.00}, ...]."""
        start, end = self._month_boundaries(months_back)
        db = get_db()
        rows = (db.table("expenses")
                  .select("date, amount")
                  .eq("user_id", get_uid())
                  .eq("category", category.lower())
                  .gte("date", start)
                  .lt("date", end)
                  .execute().data)
        monthly: dict[str, float] = {}
        for r in rows:
            key = str(r["date"])[:7]
            monthly[key] = monthly.get(key, 0) + r["amount"]
        return [
            {"month": m, "total": round(t, 2)}
            for m, t in sorted(monthly.items())
        ]

    def undo_last_expense(self) -> dict | None:
        """
        Delete the most recently inserted expense for the current user.
        Returns the deleted expense dict, or None if there was nothing to undo.
        """
        db = get_db()
        rows = (db.table("expenses")
                  .select("*")
                  .eq("user_id", get_uid())
                  .order("created_at", desc=True)
                  .limit(1)
                  .execute().data)
        if not rows:
            return None
        expense = rows[0]
        db.table("expenses").delete().eq("id", expense["id"]).execute()
        return expense


# ============================================================
# BUDGET ANALYZER
# ============================================================

class BudgetAnalyzer:

    def __init__(self):
        self.tracker = ExpenseTracker()

    def get_budgets(self):
        db = get_db()
        rows = (db.table("budgets")
                  .select("*")
                  .eq("user_id", get_uid())
                  .execute().data)
        return {r["category"]: r["monthly_limit"] for r in rows}

    def set_budget(self, category: str, limit: float):
        db = get_db()
        db.table("budgets").upsert({
            "user_id": get_uid(),
            "category": category.lower(),
            "monthly_limit": limit
        }, on_conflict="user_id,category").execute()

    def get_budget_status(self):
        now = now_local()
        days_passed = now.day
        # Actual days in the current month (not hardcoded 30)
        next_m = now.replace(day=28) + timedelta(days=4)
        days_in_month = (next_m - timedelta(days=next_m.day)).day

        # Strict calendar month boundaries
        rows = self.tracker.get_current_month_expenses()
        spending_map = {}
        for r in rows:
            cat = r["category"]
            spending_map[cat] = spending_map.get(cat, 0) + r["amount"]

        budgets = self.get_budgets()
        status = []
        for cat, limit in budgets.items():
            spent = spending_map.get(cat, 0)
            pct = (spent / limit * 100) if limit > 0 else 0
            projected = (spent / days_passed * days_in_month) if days_passed > 0 else 0
            status.append({
                "category": cat,
                "budget": limit,
                "spent": spent,
                "remaining": limit - spent,
                "percentage": round(pct, 1),
                "projected_monthly": round(projected, 0),
                "status": "over" if pct > 100 else "warning" if pct > 75 else "ok"
            })
        return status

    def get_spending_insights(self):
        insights = []
        status = self.get_budget_status()
        totals = self.tracker.get_category_totals()
        daily = self.tracker.get_daily_totals(days=7)

        for s in status:
            if s["status"] == "over":
                insights.append(
                    f"You've exceeded your {s['category']} budget! "
                    f"Spent {s['spent']:.0f} of {s['budget']:.0f} limit."
                )
            elif s["status"] == "warning":
                insights.append(
                    f"Heads up: {s['category']} is at {s['percentage']}% of budget."
                )

        if len(daily) >= 3:
            avg = sum(d["total"] for d in daily) / len(daily)
            latest = daily[-1]["total"] if daily else 0
            if latest > avg * 1.5:
                insights.append(
                    f"Today's spending ({latest:.0f}) is significantly above "
                    f"your daily average ({avg:.0f})."
                )

        if totals:
            top_cat = max(totals.items(), key=lambda x: x[1]["total"])
            insights.append(
                f"Your biggest expense category this month: {top_cat[0]} "
                f"at {top_cat[1]['total']:.0f}."
            )

        if not insights:
            insights.append("Looking good! Your spending is well within budget.")

        return insights

    def generate_context_for_llm(self):
        status      = self.get_budget_status()
        insights    = self.get_spending_insights()
        total_month = self.tracker.get_total_spent_this_month()
        total_today = sum(e["amount"] for e in self.tracker.get_today_expenses())

        # Pre-compute derived numbers so the LLM never has to do arithmetic
        now           = now_local()
        days_passed   = now.day
        # last day of current month
        next_month    = now.replace(day=28) + timedelta(days=4)
        days_in_month = (next_month - timedelta(days=next_month.day)).day
        days_remaining = days_in_month - days_passed
        daily_avg      = total_month / days_passed if days_passed > 0 else 0
        projected_eom  = daily_avg * days_in_month

        active   = [s for s in status if s["budget"] > 0]
        tot_bud  = sum(s["budget"] for s in active)
        tot_spent = sum(s["spent"]  for s in active)
        tot_left  = tot_bud - tot_spent
        tot_pct   = round(tot_spent / tot_bud * 100, 1) if tot_bud > 0 else 0

        context = (
            "USER'S FINANCIAL SNAPSHOT (all figures pre-calculated — use them exactly, do not recompute):\n"
            f"- Month-to-date spend : ${total_month:,.2f}\n"
            f"- Today's spend       : ${total_today:,.2f}\n"
            f"- Daily average       : ${daily_avg:,.2f}\n"
            f"- Days elapsed / total: {days_passed} / {days_in_month} ({days_remaining} days left)\n"
            f"- Projected month total (at current rate): ${projected_eom:,.2f}\n\n"
            "OVERALL BUDGET SUMMARY:\n"
            f"- Total budgeted  : ${tot_bud:,.2f}\n"
            f"- Total spent     : ${tot_spent:,.2f}\n"
            f"- Total remaining : ${tot_left:,.2f}  ({tot_pct}% used)\n\n"
            "PER-CATEGORY BREAKDOWN:\n"
        )

        for s in status:
            if s["budget"] > 0:
                context += (
                    f"- {s['category']:12s}: "
                    f"${s['spent']:,.2f} spent / ${s['budget']:,.2f} limit  "
                    f"(${s['remaining']:,.2f} left, {s['percentage']}%, {s['status'].upper()})\n"
                )

        context += "\nINSIGHTS:\n"
        for insight in insights:
            context += f"- {insight}\n"

        context += (
            "\nRULE: Every number above is exact. "
            "Quote them verbatim; never perform your own arithmetic on user data."
        )

        return context

    # ── Historical methods ─────────────────────────────────────

    def get_historical_budget_performance(self, months_back: int = 6) -> list[dict]:
        """For each past month, returns budget limit vs actual spent per category.
        Returns [{"month": "2026-04", "category": "food", "budget": 500,
                  "spent": 430, "status": "ok"}, ...]."""
        budgets = self.get_budgets()
        if not budgets:
            return []
        breakdown = self.tracker.get_monthly_breakdown_by_category(months_back)
        # Build lookup: (month, category) -> total
        spent_map: dict[tuple[str, str], float] = {}
        months_seen: set[str] = set()
        for row in breakdown:
            spent_map[(row["month"], row["category"])] = row["total"]
            months_seen.add(row["month"])

        results = []
        for month in sorted(months_seen):
            for cat, limit in budgets.items():
                spent = spent_map.get((month, cat), 0)
                pct = (spent / limit * 100) if limit > 0 else 0
                status = "over" if pct > 100 else "warning" if pct > 75 else "ok"
                results.append({
                    "month": month,
                    "category": cat,
                    "budget": limit,
                    "spent": round(spent, 2),
                    "percentage": round(pct, 1),
                    "status": status,
                })
        return results

    def generate_historical_context_for_llm(self, months_back: int = 3) -> str:
        """Multi-month financial context for historical queries.
        Separate from generate_context_for_llm() — only called when
        the user asks a historical/trend question."""
        summary = self.tracker.get_monthly_summary(months_back)
        perf = self.get_historical_budget_performance(months_back)
        budgets = self.get_budgets()

        if not summary:
            return (
                "HISTORICAL DATA: No spending history found yet. "
                "The user is new or has not logged expenses in previous months."
            )

        now = now_local()
        context = (
            "USER'S HISTORICAL FINANCIAL DATA "
            "(all figures pre-calculated — use them exactly, do not recompute):\n\n"
            "MONTHLY SPENDING SUMMARY:\n"
        )
        for s in summary:
            label = "(current)" if s["month"] == now.strftime("%Y-%m") else ""
            context += (
                f"- {s['month']} {label}: ${s['total']:,.2f} "
                f"({s['expense_count']} expenses)\n"
            )

        # Month-over-month change
        if len(summary) >= 2:
            prev, curr = summary[-2], summary[-1]
            change = curr["total"] - prev["total"]
            pct_change = (change / prev["total"] * 100) if prev["total"] > 0 else 0
            direction = "up" if change > 0 else "down"
            context += (
                f"\nMONTH-OVER-MONTH: ${abs(change):,.2f} {direction} "
                f"({abs(pct_change):.1f}%) from {prev['month']} to {curr['month']}\n"
            )

        # Per-category budget performance across months
        if perf and budgets:
            context += "\nBUDGET PERFORMANCE BY CATEGORY (per month):\n"
            # Group by category
            cat_months: dict[str, list] = {}
            for p in perf:
                cat_months.setdefault(p["category"], []).append(p)

            for cat, months_data in sorted(cat_months.items()):
                limit = budgets.get(cat, 0)
                if limit <= 0:
                    continue
                over_count = sum(1 for m in months_data if m["status"] == "over")
                context += f"- {cat} (budget ${limit:,.0f}/mo): "
                month_strs = [
                    f"{m['month']}=${m['spent']:,.0f}({m['status'].upper()})"
                    for m in months_data
                ]
                context += ", ".join(month_strs)
                if over_count >= 2:
                    context += f" [OVER BUDGET {over_count}/{len(months_data)} months]"
                context += "\n"

        # Identify trends
        if len(summary) >= 3:
            totals = [s["total"] for s in summary]
            increasing = all(totals[i] < totals[i+1] for i in range(len(totals)-1))
            decreasing = all(totals[i] > totals[i+1] for i in range(len(totals)-1))
            if increasing:
                context += "\nTREND: Spending has increased every month — flag this to the user.\n"
            elif decreasing:
                context += "\nTREND: Spending has decreased every month — praise the user.\n"

        context += (
            "\nRULE: Every number above is exact. "
            "Quote them verbatim; never perform your own arithmetic on user data. "
            "When discussing trends, reference specific months and amounts."
        )

        return context


# ============================================================
# INCOME TRACKER
# ============================================================

class IncomeTracker:

    def add_income(self, amount: float, source: str = "",
                   income_date: str = None):
        db = get_db()
        db.table("income").insert({
            "user_id": get_uid(),
            "amount": amount,
            "source": source,
            "date": income_date or today_local()
        }).execute()


# ============================================================
# CHAT HISTORY
# ============================================================

class ChatHistory:

    def save_message(self, role: str, content: str):
        db = get_db()
        db.table("chat_history").insert({
            "user_id": get_uid(),
            "role": role,
            "content": content
        }).execute()

    def load_history(self, limit: int = 20):
        db = get_db()
        rows = (db.table("chat_history")
                  .select("role, content")
                  .eq("user_id", get_uid())
                  .order("created_at", desc=False)
                  .limit(limit)
                  .execute().data)
        return [{"role": r["role"], "content": r["content"]} for r in rows]

    def clear_history(self):
        db = get_db()
        db.table("chat_history").delete().eq("user_id", get_uid()).execute()
