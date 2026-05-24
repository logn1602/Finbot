from pydantic import BaseModel, Field


class BudgetUpdate(BaseModel):
    """Payload for setting or updating a budget."""
    category: str = Field(..., description="Budget category")
    amount: float = Field(..., gt=0, description="Monthly budget limit")


class BudgetStatus(BaseModel):
    """Budget status for a single category."""
    category: str
    budget: float
    spent: float
    remaining: float
    percentage: float
    projected_monthly: float
    status: str  # "ok", "warning", "over"


class BudgetOverview(BaseModel):
    """Full budget overview across all categories."""
    categories: list[BudgetStatus]
    total_budget: float
    total_spent: float
    total_remaining: float
