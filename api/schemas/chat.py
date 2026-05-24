from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Payload for the main chat endpoint."""
    message: str = Field(..., min_length=1, max_length=2000)
    language: Optional[str] = None  # Auto-detected if not provided


class IntentDetail(BaseModel):
    """Parsed intent classification result."""
    intent: str
    entities: dict
    confidence: float
    time_scope: str
    language: str


class GuardrailReport(BaseModel):
    """Summary of which guardrail checks fired."""
    passed: bool
    pii_redacted: bool = False
    injection_blocked: bool = False
    scope_blocked: bool = False
    abuse_blocked: bool = False
    rate_limited: bool = False


class RAGDetail(BaseModel):
    """Metadata about RAG retrieval performed during this request."""
    chunks_retrieved: int
    topics: list[str]
    retrieval_latency_ms: float


class ChatResponse(BaseModel):
    """Full response from the chat pipeline."""
    response_text: str
    intent: IntentDetail
    guardrails: GuardrailReport
    rag: Optional[RAGDetail] = None
    action_taken: Optional[str] = None  # "expense_logged", "budget_updated", None
    latency_ms: float
