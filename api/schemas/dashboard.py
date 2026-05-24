from pydantic import BaseModel

from api.schemas.budgets import BudgetDetail


class DailyTotal(BaseModel):
    """Single day spending total."""
    date: str
    total: float


class CategoryBreakdown(BaseModel):
    """Spending total for a category (current month)."""
    category: str
    total: float
    count: int


class CurrentDashboard(BaseModel):
    """Everything the sidebar needs for the current month."""
    month_total: float
    today_total: float
    today_count: int
    budget_status: list[BudgetDetail]
    category_breakdown: list[CategoryBreakdown]
    daily_trend: list[DailyTotal]
    insights: list[str]


class MonthlySummary(BaseModel):
    """Spending summary for a single month."""
    month: str
    total: float
    expense_count: int


class MonthCategoryBreakdown(BaseModel):
    """Category spending for a specific month."""
    month: str
    category: str
    total: float


class BudgetPerformanceRow(BaseModel):
    """Budget vs actual for a category in a specific month."""
    month: str
    category: str
    budget: float
    spent: float
    percentage: float
    status: str


class HistoricalDashboard(BaseModel):
    """Multi-month analytics data for historical charts."""
    monthly_summary: list[MonthlySummary]
    category_breakdown: list[MonthCategoryBreakdown]
    budget_performance: list[BudgetPerformanceRow]
    daily_trend: list[DailyTotal]


class CategoryDrilldown(BaseModel):
    """Monthly trend for a single category."""
    category: str
    monthly_totals: list[MonthlySummary]
    budget_limit: float
