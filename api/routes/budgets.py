from fastapi import APIRouter, Depends

from api.dependencies import get_current_user, get_budget_analyzer
from api.schemas.common import APIResponse
from api.schemas.budgets import BudgetUpdate, BudgetStatus, BudgetOverview
from finance.database import BudgetAnalyzer

router = APIRouter(prefix="/api/v1/budgets", tags=["Budgets"])


@router.put("", response_model=APIResponse)
async def set_budget(
    payload: BudgetUpdate,
    user: dict = Depends(get_current_user),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
):
    """Set or update the monthly budget for a category."""
    analyzer.set_budget(category=payload.category, limit=payload.amount)
    return APIResponse(
        success=True,
        data={"category": payload.category, "monthly_limit": payload.amount},
    )


@router.get("", response_model=APIResponse)
async def get_budget_overview(
    user: dict = Depends(get_current_user),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
):
    """Full budget overview — all categories with current month spent vs limit."""
    status_list = analyzer.get_budget_status()
    categories = [BudgetStatus(**s) for s in status_list]

    total_budget = sum(s.budget for s in categories)
    total_spent = sum(s.spent for s in categories)
    total_remaining = total_budget - total_spent

    overview = BudgetOverview(
        categories=categories,
        total_budget=total_budget,
        total_spent=total_spent,
        total_remaining=total_remaining,
    )
    return APIResponse(success=True, data=overview.model_dump())


@router.get("/status", response_model=APIResponse)
async def get_budget_status(
    user: dict = Depends(get_current_user),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
):
    """Quick per-category budget status."""
    status_list = analyzer.get_budget_status()
    return APIResponse(success=True, data=[BudgetStatus(**s).model_dump() for s in status_list])
