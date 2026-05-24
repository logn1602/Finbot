"""
Chat endpoint — runs the full FinBot pipeline.

Replaces process_user_input() from app.py for the API path.

Pipeline order:
  1. Rate limit check
  2. Guardrail input checks (injection → abuse → scope → PII redaction)
  3. Intent classification (FinanceBrain.classify_intent)
  4. Financial context assembly (current month or historical based on time_scope)
  5. RAG retrieval (intent-gated: only for get_advice / query_balance)
  6. Response generation (FinanceBrain.generate_response)
  7. Action execution (add_expense / set_budget)
  8. Chat history save (PII-redacted message only)
  9. Return response with full metadata
"""

import time

from fastapi import APIRouter, Depends, Header

from api.dependencies import (
    get_budget_analyzer,
    get_chat_history,
    get_current_user,
    get_expense_tracker,
    get_brain,
    get_guardrails,
)
from api.schemas.chat import (
    ChatRequest,
    ChatResponse,
    GuardrailReport,
    IntentDetail,
    RAGDetail,
)
from api.schemas.common import APIResponse
from brain.llm import FinanceBrain, RAG_INTENTS
from finance.database import BudgetAnalyzer, ChatHistory, ExpenseTracker
from guardrails.pipeline import GuardrailPipeline

router = APIRouter(prefix="/api/v1", tags=["Chat"])


@router.post("/chat", response_model=APIResponse)
async def chat(
    payload: ChatRequest,
    user: dict = Depends(get_current_user),
    authorization: str = Header(default=""),
    x_timezone: str = Header(default="UTC"),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
    history: ChatHistory = Depends(get_chat_history),
    brain: FinanceBrain = Depends(get_brain),
    guardrails: GuardrailPipeline = Depends(get_guardrails),
):
    """Process a message through the full FinBot pipeline.

    Returns the assistant's response along with intent classification,
    guardrail reports, RAG details, action taken, and latency.
    """
    t_start = time.perf_counter()
    session_id = user["id"]

    # ── 1. Guardrail input checks ────────────────────────────
    guard_result = guardrails.check_input(payload.message, session_id=session_id)

    if not guard_result.passed:
        blocked_reason = guard_result.blocked_reason or ""
        report = GuardrailReport(
            passed=False,
            injection_blocked=(blocked_reason == "prompt_injection"),
            scope_blocked=(blocked_reason == "out_of_scope"),
            abuse_blocked=(blocked_reason == "abuse"),
            rate_limited=(blocked_reason == "rate_limit"),
        )
        latency_ms = (time.perf_counter() - t_start) * 1000
        response = ChatResponse(
            response_text=guard_result.canned_response or "",
            intent=IntentDetail(
                intent="blocked",
                entities={},
                confidence=0.0,
                time_scope="current_month",
                language=payload.language or "en",
            ),
            guardrails=report,
            latency_ms=round(latency_ms, 1),
        )
        return APIResponse(success=True, data=response.model_dump())

    # PII-redacted message used from here on
    safe_text = guard_result.sanitized_message
    pii_redacted = bool(guard_result.details.get("pii_found"))

    # ── 2. Intent classification ─────────────────────────────
    intent_data = brain.classify_intent(safe_text)
    intent_name = intent_data.get("intent", "get_advice")
    entities = intent_data.get("entities", {})
    time_scope = intent_data.get("time_scope", "current_month")
    detected_lang = payload.language or intent_data.get("language", "en")

    # ── 3. Financial context assembly ────────────────────────
    if intent_name in ("add_expense", "set_budget"):
        active_context = analyzer.generate_context_for_llm()
    elif time_scope == "historical":
        active_context = analyzer.generate_historical_context_for_llm()
    else:
        active_context = analyzer.generate_context_for_llm()

    # ── 4. RAG retrieval (intent-gated) ──────────────────────
    rag_detail = None
    rag_context = ""
    if intent_name in RAG_INTENTS and brain.retriever is not None:
        t_rag = time.perf_counter()
        try:
            chunks = brain.retriever.query(safe_text, top_k=3)
            rag_latency = (time.perf_counter() - t_rag) * 1000
            if chunks:
                rag_context = brain.retriever.format_context(safe_text, top_k=3)
                topics = list({c["source"] for c in chunks})
                rag_detail = RAGDetail(
                    chunks_retrieved=len(chunks),
                    topics=topics,
                    retrieval_latency_ms=round(rag_latency, 1),
                )
        except Exception:
            pass

    # ── 5. Response generation ───────────────────────────────
    action_taken = None

    if intent_name == "add_expense":
        amount = entities.get("amount")
        category = entities.get("category", "other")
        desc = entities.get("description", "")
        if amount and float(amount) > 0:
            tracker.add_expense(float(amount), category, desc)
            action_taken = "expense_logged"
            updated_context = analyzer.generate_context_for_llm()
            response_text = brain.generate_response(
                f"I just logged ${float(amount):,.0f} in {category}. Give a brief confirmation and budget status.",
                updated_context,
                language=detected_lang,
            )
        else:
            response_text = brain.generate_response(
                safe_text, active_context, language=detected_lang, rag_context=rag_context,
            )

    elif intent_name == "set_budget":
        amount = entities.get("amount")
        category = entities.get("category")
        if amount and category:
            analyzer.set_budget(category, float(amount))
            action_taken = "budget_updated"
            updated_context = analyzer.generate_context_for_llm()
            response_text = brain.generate_response(
                f"I just set the {category} budget to {amount}. Confirm this.",
                updated_context,
                language=detected_lang,
            )
        else:
            response_text = brain.generate_response(
                safe_text, active_context, language=detected_lang, rag_context=rag_context,
            )

    else:
        response_text = brain.generate_response(
            safe_text, active_context, language=detected_lang, rag_context=rag_context,
        )

    # ── 6. Chat history save (PII-redacted) ──────────────────
    history.save_message("user", safe_text)
    history.save_message("assistant", response_text)

    # ── 7. Build response ────────────────────────────────────
    latency_ms = (time.perf_counter() - t_start) * 1000

    response = ChatResponse(
        response_text=response_text,
        intent=IntentDetail(
            intent=intent_name,
            entities=entities,
            confidence=intent_data.get("confidence", 0.0),
            time_scope=time_scope,
            language=detected_lang,
        ),
        guardrails=GuardrailReport(
            passed=True,
            pii_redacted=pii_redacted,
        ),
        rag=rag_detail,
        action_taken=action_taken,
        latency_ms=round(latency_ms, 1),
    )
    return APIResponse(success=True, data=response.model_dump())
