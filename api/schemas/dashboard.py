from pydantic import BaseModel, Field

from api.schemas.budgets import BudgetDetail


class DailyTotal(BaseModel):
    """Single day spending total."""

    date: str = Field(description="Date (YYYY-MM-DD)")
    total: float = Field(description="Total spent on this day")


class CategoryBreakdown(BaseModel):
    """Spending total for a category in the current month."""

    category: str
    total: float = Field(description="Total spent in this category")
    count: int = Field(description="Number of expenses")


class CurrentDashboard(BaseModel):
    """Everything the UI needs for the current-month dashboard."""

    month_total: float = Field(description="Total spent this calendar month")
    today_total: float = Field(description="Total spent today")
    today_count: int = Field(description="Number of expenses logged today")
    budget_status: list[BudgetDetail] = Field(description="Per-category budget vs actual")
    category_breakdown: list[CategoryBreakdown] = Field(description="Spending grouped by category")
    daily_trend: list[DailyTotal] = Field(description="Last 7 days of daily totals")
    insights: list[str] = Field(description="Smart spending insights (e.g. overspending alerts)")


class MonthlySummary(BaseModel):
    """Spending summary for a single month."""

    month: str = Field(description="Month identifier (YYYY-MM)")
    total: float = Field(description="Total spent in this month")
    expense_count: int = Field(description="Number of expenses in this month")


class MonthCategoryBreakdown(BaseModel):
    """Category spending for a specific month."""

    month: str = Field(description="Month identifier (YYYY-MM)")
    category: str
    total: float = Field(description="Total spent in this category for the month")


class BudgetPerformanceRow(BaseModel):
    """Budget vs actual for a category in a specific month."""

    month: str = Field(description="Month identifier (YYYY-MM)")
    category: str
    budget: float = Field(description="Budget limit for this category")
    spent: float = Field(description="Actual spending")
    percentage: float = Field(description="Percentage of budget used")
    status: str = Field(description="Budget health: 'ok', 'warning', or 'over'")


class HistoricalDashboard(BaseModel):
    """Multi-month analytics data for historical charts."""

    monthly_summary: list[MonthlySummary]
    category_breakdown: list[MonthCategoryBreakdown]
    budget_performance: list[BudgetPerformanceRow]
    daily_trend: list[DailyTotal]


class CategoryDrilldown(BaseModel):
    """Monthly trend for a single category vs its budget."""

    category: str
    monthly_totals: list[MonthlySummary] = Field(description="Per-month spending for this category")
    budget_limit: float = Field(description="Current budget limit (0 if unset)")
