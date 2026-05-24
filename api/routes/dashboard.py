from fastapi import APIRouter, Depends

from api.dependencies import get_budget_analyzer, get_current_user, get_expense_tracker
from api.schemas.budgets import BudgetDetail
from api.schemas.common import APIResponse
from api.schemas.dashboard import (
    BudgetPerformanceRow,
    CategoryBreakdown,
    CategoryDrilldown,
    CurrentDashboard,
    DailyTotal,
    HistoricalDashboard,
    MonthCategoryBreakdown,
    MonthlySummary,
)
from finance.database import BudgetAnalyzer, ExpenseTracker

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/current", response_model=APIResponse)
async def get_current_dashboard(
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
):
    """Current month dashboard data: totals, budgets, category breakdown, trend, insights."""
    month_total = tracker.get_total_spent_this_month()
    today_expenses = tracker.get_today_expenses()
    today_total = sum(e["amount"] for e in today_expenses)
    today_count = len(today_expenses)

    budget_status = [BudgetDetail(**s) for s in analyzer.get_budget_status()]

    cat_totals = tracker.get_category_totals()
    category_breakdown = [
        CategoryBreakdown(category=cat, total=data["total"], count=data["count"])
        for cat, data in cat_totals.items()
    ]

    daily_raw = tracker.get_daily_totals(days=7)
    daily_trend = [DailyTotal(date=d["date"], total=d["total"]) for d in daily_raw]

    insights = analyzer.get_spending_insights()

    dashboard = CurrentDashboard(
        month_total=month_total,
        today_total=today_total,
        today_count=today_count,
        budget_status=budget_status,
        category_breakdown=category_breakdown,
        daily_trend=daily_trend,
        insights=insights,
    )
    return APIResponse(success=True, data=dashboard.model_dump())


@router.get("/historical", response_model=APIResponse)
async def get_historical_dashboard(
    months: int = 6,
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
):
    """Multi-month historical analytics: monthly summaries, category breakdowns,
    budget performance, and daily spending trend."""
    monthly_raw = tracker.get_monthly_summary(months_back=months)
    monthly_summary = [MonthlySummary(**m) for m in monthly_raw]

    cat_raw = tracker.get_monthly_breakdown_by_category(months_back=months)
    category_breakdown = [MonthCategoryBreakdown(**c) for c in cat_raw]

    perf_raw = analyzer.get_historical_budget_performance(months_back=months)
    budget_performance = [BudgetPerformanceRow(**p) for p in perf_raw]

    trend_raw = tracker.get_spending_trend(days=months * 30)
    daily_trend = [DailyTotal(date=d["date"], total=d["total"]) for d in trend_raw]

    dashboard = HistoricalDashboard(
        monthly_summary=monthly_summary,
        category_breakdown=category_breakdown,
        budget_performance=budget_performance,
        daily_trend=daily_trend,
    )
    return APIResponse(success=True, data=dashboard.model_dump())


@router.get("/category/{category}", response_model=APIResponse)
async def get_category_drilldown(
    category: str,
    months: int = 6,
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
):
    """Monthly spending trend for a specific category vs its budget limit."""
    trend_raw = tracker.get_category_trend(category, months_back=months)
    monthly_totals = [
        MonthlySummary(month=m["month"], total=m["total"], expense_count=0)
        for m in trend_raw
    ]

    budgets = analyzer.get_budgets()
    budget_limit = budgets.get(category.lower(), 0)

    drilldown = CategoryDrilldown(
        category=category,
        monthly_totals=monthly_totals,
        budget_limit=budget_limit,
    )
    return APIResponse(success=True, data=drilldown.model_dump())
