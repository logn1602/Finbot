"""
Voice endpoints — STT, TTS, and full voice conversation.

/voice/transcribe : audio file → text + language
/voice/synthesize : text + language → base64 MP3
/voice/converse   : audio in → STT → chat pipeline → TTS → text + audio out
"""

import base64
import os
import tempfile
import time

from fastapi import APIRouter, Depends, File, Header, UploadFile

from api.dependencies import (
    get_brain,
    get_budget_analyzer,
    get_chat_history,
    get_current_user,
    get_expense_tracker,
    get_guardrails,
)
from api.schemas.chat import IntentDetail, RAGDetail
from api.schemas.common import APIResponse
from api.schemas.voice import ConverseResponse, STTResponse, TTSRequest, TTSResponse
from brain.llm import FinanceBrain, RAG_INTENTS
from finance.database import BudgetAnalyzer, ChatHistory, ExpenseTracker
from guardrails.pipeline import GuardrailPipeline
from observability import MetricsCollector, RequestTracker, track_error
from voice.stt import SpeechToText
from voice.tts import TextToSpeech

router = APIRouter(prefix="/api/v1/voice", tags=["Voice"])

# Shared instances — STT holds Groq client, TTS is stateless config
_stt = None
_tts = None


def _get_stt() -> SpeechToText:
    global _stt
    if _stt is None:
        _stt = SpeechToText()
    return _stt


def _get_tts() -> TextToSpeech:
    global _tts
    if _tts is None:
        _tts = TextToSpeech(default_lang="en", gender="male")
    return _tts


async def _synthesize_to_base64(text: str, language: str) -> tuple[str, str, float]:
    """Run TTS, read the file, base64-encode, clean up. Returns (b64, voice, latency_ms)."""
    tts = _get_tts()
    voice = tts.get_voice_for_language(language)

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        temp_path = f.name

    try:
        t0 = time.perf_counter()
        await tts._generate_audio(text, temp_path, voice)
        latency_ms = (time.perf_counter() - t0) * 1000

        with open(temp_path, "rb") as f:
            audio_b64 = base64.b64encode(f.read()).decode("utf-8")
    finally:
        if os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except PermissionError:
                pass

    return audio_b64, voice, latency_ms


async def _speak(text: str, language: str, req: RequestTracker) -> str:
    """Return the reply as base64 audio, or "" if speech fails, so the user still gets the text."""
    req.start_stage("tts")
    try:
        audio_b64, _, _ = await _synthesize_to_base64(text, language)
        req.end_stage()
        return audio_b64
    except Exception as e:
        track_error("tts", e, req.request_id, tracker=req)
        return ""


@router.post("/transcribe", response_model=APIResponse)
async def transcribe(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    """Transcribe an audio file to text using Groq Whisper Large V3.

    Accepts audio as multipart/form-data. Returns transcribed text and detected language.
    """
    t0 = time.perf_counter()
    audio_bytes = await file.read()
    stt = _get_stt()
    result = stt.transcribe_bytes(audio_bytes)
    latency_ms = (time.perf_counter() - t0) * 1000

    response = STTResponse(
        text=result["text"],
        detected_language=result["language"],
        latency_ms=round(latency_ms, 1),
    )
    return APIResponse(success=True, data=response.model_dump())


@router.post("/synthesize", response_model=APIResponse)
async def synthesize(
    payload: TTSRequest,
    user: dict = Depends(get_current_user),
):
    """Convert text to speech using Edge-TTS. Returns base64-encoded MP3 audio."""
    audio_b64, voice, latency_ms = await _synthesize_to_base64(payload.text, payload.language)

    response = TTSResponse(
        audio_base64=audio_b64,
        voice_used=voice,
        latency_ms=round(latency_ms, 1),
    )
    return APIResponse(success=True, data=response.model_dump())


@router.post("/converse", response_model=APIResponse)
async def converse(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    authorization: str = Header(default=""),
    x_timezone: str = Header(default="UTC"),
    tracker: ExpenseTracker = Depends(get_expense_tracker),
    analyzer: BudgetAnalyzer = Depends(get_budget_analyzer),
    history: ChatHistory = Depends(get_chat_history),
    brain: FinanceBrain = Depends(get_brain),
    guardrails: GuardrailPipeline = Depends(get_guardrails),
):
    """Full voice conversation: audio in → STT → chat pipeline → TTS → text + audio out.

    One-call endpoint for voice clients. Send audio, get back the assistant's
    text response plus synthesized audio.
    """
    t_start = time.perf_counter()
    session_id = user["id"]

    req = RequestTracker()
    req.metadata["mode"] = "voice"
    metrics = MetricsCollector()
    metrics.inc("requests_total")
    metrics.inc("voice_requests")

    # ── STT ───────────────────────────────────────────────────
    req.start_stage("stt")
    audio_bytes = await file.read()
    stt = _get_stt()
    stt_result = stt.transcribe_bytes(audio_bytes)
    req.end_stage()

    if not stt_result["text"]:
        req.log_summary()
        return APIResponse(success=False, error="Could not transcribe audio — try speaking louder")

    user_text = stt_result["text"]
    detected_lang = stt_result["language"]
    req.metadata["text_length"] = len(user_text)

    # ── Guardrails ────────────────────────────────────────────
    guard_result = guardrails.check_input(user_text, session_id=session_id, tracker=req)

    if not guard_result.passed:
        metrics.inc("requests_blocked")
        req.metadata["blocked_reason"] = guard_result.blocked_reason
        canned = guard_result.canned_response or ""
        audio_b64 = await _speak(canned, detected_lang, req)
        req.log_summary()
        metrics.record_latency("request", req.total_ms)

        response = ConverseResponse(
            user_text=user_text,
            text_response=canned,
            audio_base64=audio_b64,
            intent=IntentDetail(
                intent="blocked", entities={}, confidence=0.0,
                time_scope="current_month", language=detected_lang,
            ),
            detected_language=detected_lang,
            latency_ms=round((time.perf_counter() - t_start) * 1000, 1),
        )
        return APIResponse(success=True, data=response.model_dump())

    safe_text = guard_result.sanitized_message

    # ── Intent + context + RAG + response (same as chat endpoint) ─
    intent_data = brain.classify_intent(safe_text, tracker=req)
    intent_name = intent_data.get("intent", "get_advice")
    entities = intent_data.get("entities", {})
    time_scope = intent_data.get("time_scope", "current_month")
    req.metadata["intent"] = intent_name

    req.start_stage("context_assembly")
    try:
        if intent_name in ("add_expense", "set_budget"):
            active_context = analyzer.generate_context_for_llm()
        elif time_scope == "historical":
            active_context = analyzer.generate_historical_context_for_llm()
        else:
            active_context = analyzer.generate_context_for_llm()
        req.end_stage()
    except Exception as e:
        track_error("context_assembly", e, req.request_id, tracker=req)
        active_context = ""

    rag_context = ""
    if intent_name in RAG_INTENTS and brain.retriever is not None:
        req.start_stage("rag_retrieval")
        try:
            rag_context = brain.retriever.format_context(safe_text, top_k=3)
            req.end_stage()
        except Exception as e:
            track_error("rag_retrieval", e, req.request_id, tracker=req)

    # ── Action + response generation ─────────────────────────
    # Load per-user conversation history from the database so the shared
    # FinanceBrain singleton doesn't mix messages across users.
    try:
        user_history = history.load_history(limit=20)
    except Exception:
        user_history = []

    if intent_name == "add_expense":
        amount = entities.get("amount")
        category = entities.get("category", "other")
        desc = entities.get("description", "")
        if amount and float(amount) > 0:
            req.start_stage("db_write")
            try:
                tracker.add_expense(float(amount), category, desc)
                req.end_stage()
            except Exception as e:
                track_error("db_write", e, req.request_id, tracker=req)
            updated_context = analyzer.generate_context_for_llm()
            response_text = brain.generate_response(
                f"I just logged ${float(amount):,.2f} in {category}. Give a brief confirmation and budget status.",
                updated_context, language=detected_lang, tracker=req,
                conversation_history=user_history,
            )
        else:
            response_text = brain.generate_response(
                safe_text, active_context, language=detected_lang, rag_context=rag_context,
                tracker=req,
                conversation_history=user_history,
            )
    elif intent_name == "set_budget":
        amount = entities.get("amount")
        category = entities.get("category")
        if amount and category:
            req.start_stage("db_write")
            try:
                analyzer.set_budget(category, float(amount))
                req.end_stage()
            except Exception as e:
                track_error("db_write", e, req.request_id, tracker=req)
            updated_context = analyzer.generate_context_for_llm()
            response_text = brain.generate_response(
                f"I just set the {category} budget to {amount}. Confirm this.",
                updated_context, language=detected_lang, tracker=req,
                conversation_history=user_history,
            )
        else:
            response_text = brain.generate_response(
                safe_text, active_context, language=detected_lang, rag_context=rag_context,
                tracker=req,
                conversation_history=user_history,
            )
    else:
        response_text = brain.generate_response(
            safe_text, active_context, language=detected_lang, rag_context=rag_context,
            tracker=req,
            conversation_history=user_history,
        )

    # ── Chat history (PII-redacted) ──────────────────────────
    try:
        history.save_message("user", safe_text)
        history.save_message("assistant", response_text)
    except Exception as e:
        track_error("chat_history", e, req.request_id)

    # ── TTS ───────────────────────────────────────────────────
    audio_b64 = await _speak(response_text, detected_lang, req)

    req.log_summary()
    metrics.record_latency("request", req.total_ms)
    latency_ms = (time.perf_counter() - t_start) * 1000

    response = ConverseResponse(
        user_text=user_text,
        text_response=response_text,
        audio_base64=audio_b64,
        intent=IntentDetail(
            intent=intent_name,
            entities=entities,
            confidence=intent_data.get("confidence", 0.0),
            time_scope=time_scope,
            language=detected_lang,
        ),
        detected_language=detected_lang,
        latency_ms=round(latency_ms, 1),
    )
    return APIResponse(success=True, data=response.model_dump())
