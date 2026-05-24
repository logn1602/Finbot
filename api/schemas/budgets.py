from pydantic import BaseModel, Field


class BudgetRequest(BaseModel):
    """Payload for setting or updating a monthly budget."""

    category: str = Field(..., description="Budget category (e.g. food, transport, bills)")
    limit: float = Field(..., gt=0, description="Monthly spending limit")

    model_config = {
        "json_schema_extra": {
            "examples": [{"category": "food", "limit": 600}],
        },
    }


class BudgetDetail(BaseModel):
    """Budget status for a single category in the current month."""

    category: str
    budget: float = Field(description="Monthly budget limit")
    spent: float = Field(description="Amount spent so far this month")
    remaining: float = Field(description="Budget remaining (budget - spent)")
    percentage: float = Field(description="Percentage of budget used (0-100+)")
    projected_monthly: float = Field(description="Projected total by end of month based on current pace")
    status: str = Field(description="Budget health: 'ok', 'warning', or 'over'")


class BudgetOverview(BaseModel):
    """Full budget overview across all categories."""

    categories: list[BudgetDetail]
    total_budget: float = Field(description="Sum of all category budget limits")
    total_spent: float = Field(description="Sum of all category spending")
    total_remaining: float = Field(description="Total budget minus total spent")
