"""
Shared FastAPI dependencies — authentication, database services, and core components.

All request-scoped dependencies extract the user from the JWT token and set
contextvars so that existing finance/database.py classes work without
constructor changes.
"""

import secrets
from functools import lru_cache

from fastapi import Depends, Header, HTTPException

from api.config import Settings, get_settings
from api.middleware.auth import verify_supabase_token
from finance.database import ExpenseTracker, BudgetAnalyzer, ChatHistory, set_request_context
from guardrails.pipeline import GuardrailPipeline


async def get_current_user(authorization: str = Header(default="")) -> dict:
    """Extract and validate the Supabase JWT from the Authorization header.

    Returns:
        dict with keys: id, email
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid Authorization header format. Expected: Bearer <token>")

    token = parts[1].strip()
    return verify_supabase_token(token)


async def require_admin_token(
    x_admin_token: str = Header(default=""),
    settings: Settings = Depends(get_settings),
) -> None:
    """Allow the request only if X-Admin-Token matches FINBOT_ADMIN_TOKEN."""
    expected = settings.FINBOT_ADMIN_TOKEN.strip()
    # Compared as bytes because compare_digest raises on non-ASCII strings
    if not expected or not secrets.compare_digest(x_admin_token.encode(), expected.encode()):
        raise HTTPException(status_code=403, detail="Admin token required")


def _set_user_context(authorization: str, user: dict, timezone: str = "UTC"):
    """Set contextvars for the current request so database helpers work."""
    token = authorization.split(" ", 1)[1].strip()
    set_request_context(
        access_token=token,
        user_id=user["id"],
        timezone=timezone,
    )


async def get_expense_tracker(
    user: dict = Depends(get_current_user),
    authorization: str = Header(default=""),
    x_timezone: str = Header(default="UTC"),
) -> ExpenseTracker:
    """Return an ExpenseTracker with user context set via contextvars."""
    _set_user_context(authorization, user, x_timezone)
    return ExpenseTracker()


async def get_budget_analyzer(
    user: dict = Depends(get_current_user),
    authorization: str = Header(default=""),
    x_timezone: str = Header(default="UTC"),
) -> BudgetAnalyzer:
    """Return a BudgetAnalyzer with user context set via contextvars."""
    _set_user_context(authorization, user, x_timezone)
    return BudgetAnalyzer()


async def get_chat_history(
    user: dict = Depends(get_current_user),
    authorization: str = Header(default=""),
    x_timezone: str = Header(default="UTC"),
) -> ChatHistory:
    """Return a ChatHistory with user context set via contextvars."""
    _set_user_context(authorization, user, x_timezone)
    return ChatHistory()


@lru_cache
def get_brain():
    """Return a cached FinanceBrain instance.

    Cached because FinanceBrain holds the Groq client and lazy-loaded
    RAG retriever — recreating per request wastes resources.
    """
    from brain.llm import FinanceBrain
    return FinanceBrain()


@lru_cache
def get_guardrails() -> GuardrailPipeline:
    """Return a cached GuardrailPipeline instance.

    The pipeline's rate limiter stores timestamps in memory,
    so a single shared instance is correct for the API process.
    """
    return GuardrailPipeline()
