from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Payload for the main chat endpoint."""

    message: str = Field(..., min_length=1, max_length=2000, description="User message (natural language, any supported language)")
    language: Optional[str] = Field(default=None, description="ISO language code — auto-detected from message if omitted")

    model_config = {
        "json_schema_extra": {
            "examples": [{"message": "how much did I spend this month?"}],
        },
    }


class IntentDetail(BaseModel):
    """Parsed intent classification result from the LLM."""

    intent: str = Field(description="Classified intent (add_expense, query_balance, get_advice, set_budget, greeting, goodbye, blocked)")
    entities: dict = Field(description="Extracted entities (amount, category, etc.)")
    confidence: float = Field(description="Classification confidence 0.0-1.0")
    time_scope: str = Field(description="'current_month' or 'historical'")
    language: str = Field(description="Detected language code (e.g. 'en', 'hi', 'ta')")


class GuardrailReport(BaseModel):
    """Summary of which guardrail checks fired on this request."""

    passed: bool = Field(description="True if the message passed all guardrail checks")
    pii_redacted: bool = Field(default=False, description="True if PII was found and redacted from the message")
    injection_blocked: bool = Field(default=False, description="True if prompt injection was detected and blocked")
    scope_blocked: bool = Field(default=False, description="True if the message was off-topic (non-financial)")
    abuse_blocked: bool = Field(default=False, description="True if abusive language was detected")
    rate_limited: bool = Field(default=False, description="True if the user hit the rate limit")


class RAGDetail(BaseModel):
    """Metadata about RAG retrieval performed during this request."""

    chunks_retrieved: int = Field(description="Number of knowledge chunks retrieved")
    topics: list[str] = Field(description="Source topics of retrieved chunks")
    retrieval_latency_ms: float = Field(description="Time spent on vector search (ms)")


class ChatResponse(BaseModel):
    """Full response from the chat pipeline."""

    response_text: str = Field(description="Assistant's natural-language response")
    intent: IntentDetail
    guardrails: GuardrailReport
    rag: Optional[RAGDetail] = Field(default=None, description="RAG metadata (only for advice/query intents)")
    action_taken: Optional[str] = Field(default=None, description="Side effect: 'expense_logged', 'budget_updated', or null")
    latency_ms: float = Field(description="Total request processing time (ms)")
