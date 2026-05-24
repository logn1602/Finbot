from fastapi import APIRouter, Depends

from api.dependencies import get_current_user, get_expense_tracker
from api.schemas.common import APIResponse
from api.schemas.expenses import ExpenseRequest, ExpenseDetail, ExpenseListResponse, CategorySummary
from finance.database import ExpenseTracker
from guardrails.pii import PIIRedactor

router = APIRouter(prefix="/api/v1/expenses", tags=["Expenses"])

_pii = PIIRedactor()


def _rows_to_details(rows: list[dict]) -> list[ExpenseDetail]:
    """Convert raw database rows to ExpenseDetail models."""
    return [
        ExpenseDetail(
            id=r.get("id"),
            amount=r["amount"],
            category=r["category"],
            description=r.get("description", ""),
            date=str(r["date"]),
        )
        for r in rows
    ]


@router.post("", response_model=APIResponse, status_code=201)
async def add_expense(
    payload: ExpenseRequest,
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
):
    """Log a new expense. PII in the description is redacted before storage."""
    description = payload.description or ""
    if description:
        pii_result = _pii.redact(description)
        description = pii_result.redacted_text

    result = tracker.add_expense(
        amount=payload.amount,
        category=payload.category,
        description=description,
    )
    return APIResponse(success=True, data=ExpenseDetail(**result).model_dump())


@router.get("", response_model=APIResponse)
async def list_expenses(
    category: str = None,
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
):
    """List current month expenses, optionally filtered by category."""
    rows = tracker.get_current_month_expenses()
    if category:
        rows = [r for r in rows if r.get("category", "").lower() == category.lower()]
    total = sum(r["amount"] for r in rows)
    expenses = _rows_to_details(rows)
    return APIResponse(
        success=True,
        data=ExpenseListResponse(expenses=expenses, total=total, count=len(expenses)).model_dump(),
    )


@router.get("/today", response_model=APIResponse)
async def list_today_expenses(
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
):
    """Get today's expenses and total."""
    rows = tracker.get_today_expenses()
    total = sum(r["amount"] for r in rows)
    expenses = _rows_to_details(rows)
    return APIResponse(
        success=True,
        data=ExpenseListResponse(expenses=expenses, total=total, count=len(expenses)).model_dump(),
    )


@router.get("/monthly-total", response_model=APIResponse)
async def get_monthly_total(
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
):
    """Get the current month's total spending."""
    total = tracker.get_total_spent_this_month()
    return APIResponse(success=True, data={"total": total})


@router.get("/by-category", response_model=APIResponse)
async def list_by_category(
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
):
    """Get current month spending grouped by category."""
    totals = tracker.get_category_totals()
    categories = [
        CategorySummary(category=cat, total=data["total"], count=data["count"]).model_dump()
        for cat, data in totals.items()
    ]
    return APIResponse(success=True, data=categories)


@router.delete("/last", response_model=APIResponse)
async def undo_last_expense(
    user: dict = Depends(get_current_user),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
):
    """Undo (delete) the most recently logged expense."""
    deleted = tracker.undo_last_expense()
    if not deleted:
        return APIResponse(success=False, error="No expense to undo")
    return APIResponse(success=True, data=deleted)
