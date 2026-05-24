from typing import Optional

from pydantic import BaseModel, Field


class ExpenseRequest(BaseModel):
    """Payload for logging a new expense."""
    amount: float = Field(..., gt=0, description="Expense amount (positive)")
    category: str = Field(..., description="Expense category")
    description: Optional[str] = Field(default="", description="Optional description (PII will be redacted)")


class ExpenseDetail(BaseModel):
    """Single expense record."""
    id: Optional[str] = None
    amount: float
    category: str
    description: str = ""
    date: str
    status: Optional[str] = None


class ExpenseListResponse(BaseModel):
    """List of expenses with summary totals."""
    expenses: list[ExpenseDetail]
    total: float
    count: int


class CategorySummary(BaseModel):
    """Spending total for a single category."""
    category: str
    total: float
    count: int
