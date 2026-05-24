from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class APIResponse(BaseModel):
    """Standard API response wrapper used across all endpoints."""

    success: bool = Field(description="Whether the request succeeded")
    data: Optional[Any] = Field(default=None, description="Response payload (shape varies by endpoint)")
    error: Optional[str] = Field(default=None, description="Error message when success is false")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Server UTC timestamp")
