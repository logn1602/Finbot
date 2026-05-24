from typing import Optional

from pydantic import BaseModel, Field


class ExpenseRequest(BaseModel):
    """Payload for logging a new expense."""

    amount: float = Field(..., gt=0, description="Expense amount (positive)")
    category: str = Field(..., description="Expense category (e.g. food, transport, bills)")
    description: Optional[str] = Field(default="", description="Optional note — PII is auto-redacted before storage")

    model_config = {
        "json_schema_extra": {
            "examples": [{"amount": 45.50, "category": "food", "description": "lunch with colleagues"}],
        },
    }


class ExpenseDetail(BaseModel):
    """Single expense record returned from the database."""

    id: Optional[str] = Field(default=None, description="Database record ID")
    amount: float = Field(description="Expense amount")
    category: str = Field(description="Expense category")
    description: str = Field(default="", description="Description (PII redacted)")
    date: str = Field(description="Date the expense was recorded (YYYY-MM-DD)")
    status: Optional[str] = Field(default=None, description="Write status (e.g. 'recorded')")


class ExpenseListResponse(BaseModel):
    """List of expenses with summary totals."""

    expenses: list[ExpenseDetail]
    total: float = Field(description="Sum of all expense amounts in the list")
    count: int = Field(description="Number of expenses in the list")


class CategorySummary(BaseModel):
    """Spending total for a single category."""

    category: str
    total: float = Field(description="Total spent in this category")
    count: int = Field(description="Number of expenses in this category")
