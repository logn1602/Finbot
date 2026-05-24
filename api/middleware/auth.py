"""
Supabase JWT authentication for FastAPI.

Validates Bearer tokens by calling Supabase's auth.get_user().
Returns user info (id, email) or raises HTTP 401.
"""

import os

from fastapi import HTTPException


def _get_supabase_client():
    """Create an unauthenticated Supabase client for token verification."""
    from supabase import create_client

    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_ANON_KEY", "")
    if not url or not key:
        raise HTTPException(
            status_code=500,
            detail="Supabase configuration missing",
        )
    return create_client(url, key)


def verify_supabase_token(token: str) -> dict:
    """Validate a Supabase JWT and return user info.

    Returns:
        dict with keys: id, email

    Raises:
        HTTPException 401 on missing, expired, or malformed tokens.
    """
    if not token or not token.strip():
        raise HTTPException(status_code=401, detail="Missing authentication token")

    try:
        sb = _get_supabase_client()
        user_response = sb.auth.get_user(token)
    except Exception as exc:
        error_msg = str(exc).lower()
        if "expired" in error_msg:
            raise HTTPException(status_code=401, detail="Token has expired")
        if "invalid" in error_msg or "malformed" in error_msg:
            raise HTTPException(status_code=401, detail="Invalid authentication token")
        raise HTTPException(status_code=401, detail="Authentication failed")

    if not user_response or not user_response.user:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    user = user_response.user
    return {
        "id": user.id,
        "email": user.email or "",
    }
