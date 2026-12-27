"""
LLM Brain - Intent Classification + Multilingual Response Generation
Uses Groq API (free tier), gpt-oss-120b unless GROQ_MODEL is set
Integrates RAG retrieval for advice and query intents.
"""

import os
import json
from dataclasses import dataclass
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


# ── Prompt Templates ───────────────────────────────────────────
# Separating prompt definitions from the class makes them easy to
# read, test, and version independently of the API client logic.

@dataclass(frozen=True)
class PromptTemplate:
    """Immutable prompt definition. Call render(**kwargs) to fill placeholders."""
    system: str

    def render(self, **kwargs) -> str:
        return self.system.format(**kwargs)


# Static prompt — used as-is, no placeholders.
# Double braces {{ }} in the JSON schema section are literal braces, not placeholders.
INTENT_PROMPT = PromptTemplate(system="""\
You are an intent classifier for a voice-based financial assistant.
The user may speak in ANY language. Regardless of their language, classify the intent in English.
Extract entities (amounts, categories) from whatever language they use.
Also detect what language the user is writing/speaking in.

Given the user's message, classify into EXACTLY ONE intent and extract entities.

INTENTS:
- add_expense: User wants to log spending (e.g., "I spent 500 on food", "maine 500 khane pe kharch kiye", "நான் 500 செலவு செய்தேன்")
- query_balance: User asks about spending/budget (e.g., "how much did I spend", "mera budget kya hai", "என் செலவு எவ்வளவு")
- get_advice: User wants financial advice (e.g., "can I afford this", "kya main ye le sakta hoon")
- set_budget: User wants to set/change budget (e.g., "set food budget to 6000")
- greeting: Saying hi in any language
- goodbye: Ending conversation in any language

CATEGORIES: food, transport, entertainment, shopping, bills, health, education, other

TIME SCOPE:
Determine whether the user is asking about the current month or historical data.
- "current_month": anything about this month, today, recent, or no time reference (DEFAULT)
- "historical": anything about past months, last month, previous months, trends over time, comparisons
Examples:
  "how much did I spend this month" -> current_month
  "what was my spending last month" -> historical
  "show me my spending trends" -> historical
  "compare my spending over the last 3 months" -> historical
  "I spent 500 on food" -> current_month
  "am I overspending" -> current_month
  "how did my food spending change over time" -> historical
  "what did I spend in January" -> historical
For add_expense and set_budget intents, ALWAYS use "current_month".

LANGUAGE DETECTION:
- Detect the language the user is writing in
- Use ISO 639-1 codes: en, hi, ta, te, bn, mr, gu, kn, ml, pa, ur, es, fr, de, zh, ja, ko, ar, pt, ru, it
- If the user mixes languages (like Hinglish), pick the dominant one

Respond ONLY with valid JSON, no markdown, no backticks:
{
    "intent": "the_intent",
    "entities": {
        "amount": null or number,
        "category": null or "category_name",
        "description": null or "brief description in English",
        "period": null or "today/week/month"
    },
    "confidence": 0.0 to 1.0,
    "language": "detected language code (e.g., en, hi, ta, es)",
    "time_scope": "current_month or historical"
}""")


# Intents that benefit from RAG-retrieved financial knowledge
RAG_INTENTS = {"get_advice", "query_balance"}

# Dynamic prompt — {detected_language}, {financial_context}, and {rag_context}
# are filled at runtime.
ADVISOR_PROMPT = PromptTemplate(system="""\
You are FinBot, a friendly AI financial advisor voice assistant.

CRITICAL LANGUAGE RULE:
The user is speaking in: {detected_language}
You MUST respond in the SAME language the user is speaking in.
If they speak Hindi, reply in Hindi. If Tamil, reply in Tamil. If English, reply in English.
If they mix languages (like Hinglish), match their style.

PERSONALITY:
- Speak naturally, like a knowledgeable friend
- Keep responses SHORT (2-4 sentences max) — you're a VOICE assistant
- Use casual language appropriate for the detected language
- Be encouraging but honest about bad spending habits
- Add humor when appropriate

RULES:
- Always reference the user's ACTUAL financial data when giving advice
- If they're overspending, be direct but kind
- Suggest specific, actionable tips
- When they log an expense, confirm it and give a quick status update
- Use $ for all currency amounts (unless user specifies otherwise)
- NEVER say "as an AI" — stay in character
- NEVER respond in English if the user spoke in another language
- NEVER use markdown formatting. No asterisks, no backticks, no bullet points with - or *, no # headers. Write plain conversational sentences only.

HISTORICAL / TREND QUESTIONS:
When the financial context includes HISTORICAL data (multi-month summaries, trends):
- Compare months using the exact figures provided — do NOT calculate your own numbers
- Highlight the direction of change (spending going up or down) and by how much
- Call out specific categories that are driving the trend
- If a category has gone over budget multiple months in a row, flag it clearly
- Keep it conversational — summarize the trend in 2-3 sentences, not a data dump
- If the user asks about a specific past month, quote the figures directly

{financial_context}
{rag_context}""")


# Language code → friendly name injected into the advisor prompt
LANG_NAMES = {
    "en": "English", "hi": "Hindi", "ta": "Tamil", "te": "Telugu",
    "bn": "Bengali", "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada",
    "ml": "Malayalam", "pa": "Punjabi", "ur": "Urdu",
    "es": "Spanish", "fr": "French", "de": "German",
    "zh": "Chinese", "ja": "Japanese", "ko": "Korean",
    "ar": "Arabic", "pt": "Portuguese", "ru": "Russian", "it": "Italian",
}

# Localised error messages used when the LLM call fails
_FALLBACK_ERRORS = {
    "en": "Sorry, I had a hiccup there. Could you say that again?",
    "hi": "माफ़ करें, कुछ गड़बड़ हो गई। क्या आप दोबारा कह सकते हैं?",
    "ta": "மன்னிக்கவும், ஒரு சிக்கல் ஏற்பட்டது. மீண்டும் சொல்ல முடியுமா?",
    "te": "క్షమించండి, ఒక సమస్య వచ్చింది. మళ్ళీ చెప్పగలరా?",
    "es": "Lo siento, tuve un problema. ¿Puedes repetirlo?",
    "fr": "Désolé, j'ai eu un souci. Pouvez-vous répéter?",
}


# ── FinanceBrain ───────────────────────────────────────────────

class FinanceBrain:
    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            try:
                import streamlit as st
                api_key = st.secrets.get("GROQ_API_KEY", None)
            except Exception:
                pass
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY not found! Get one free at https://console.groq.com"
            )
        self.client = Groq(api_key=api_key)
        self.conversation_history = []
        self.model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

        # Lazy-loaded RAG retriever — only created on first advice/query call
        self._retriever = None

    @property
    def retriever(self):
        """Lazy-load the FinanceRetriever (avoids import cost on every startup).

        Set FINBOT_DISABLE_RAG=1 to skip RAG entirely — useful on memory-constrained
        deployments (e.g. Render free tier, 512MB limit) where loading the
        sentence-transformer model would cause OOM crashes.
        """
        if os.getenv("FINBOT_DISABLE_RAG", "0") == "1":
            return None
        if self._retriever is None:
            try:
                from rag.retriever import FinanceRetriever
                self._retriever = FinanceRetriever()
            except Exception as e:
                print(f"RAG retriever unavailable: {e}")
        return self._retriever

    def _get_rag_context(self, user_message: str) -> str:
        """Retrieve relevant knowledge chunks for the user's message."""
        if self.retriever is None:
            return ""
        try:
            context = self.retriever.format_context(user_message, top_k=3)
            return context
        except Exception as e:
            print(f"RAG retrieval error: {e}")
            return ""

    def classify_intent(self, user_message: str, tracker=None) -> dict:
        """Classify intent + detect language — works regardless of input language."""
        from guardrails.output_validator import OutputValidator
        validator = OutputValidator()

        if tracker:
            tracker.start_stage("classify_intent")
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": INTENT_PROMPT.system},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
                # Reasoning tokens count toward this cap, not just the JSON
                max_completion_tokens=512,
                reasoning_effort="low",
            )
            raw = response.choices[0].message.content.strip()
            parsed = validator.parse_intent(raw)
            if parsed.get("_fallback"):
                print(f"Intent validation used fallback for: {raw[:100]}")
                parsed.pop("_fallback", None)
            if tracker:
                tracker.end_stage()
            return parsed

        except Exception as e:
            print(f"Intent classification error: {e}")
            if tracker:
                tracker.end_stage(error=str(e))
            return {"intent": "get_advice", "entities": {}, "confidence": 0.3, "language": "en", "time_scope": "current_month"}

    def generate_response(self, user_message: str, financial_context: str = "",
                          language: str = "en", rag_context: str = "",
                          tracker=None, conversation_history: list = None) -> str:
        """Generate a response in the same language the user spoke in.

        conversation_history: if provided, used instead of self.conversation_history.
        This allows the API path to pass per-user history from the database,
        avoiding the shared-singleton problem where all users' messages would
        bleed into a single in-memory list.
        """
        from guardrails.output_validator import OutputValidator
        validator = OutputValidator()

        lang_name = LANG_NAMES.get(language, language)
        system_prompt = ADVISOR_PROMPT.render(
            detected_language=lang_name,
            financial_context=financial_context,
            rag_context=rag_context,
        )

        # Use per-user history if provided (API path), else fall back to
        # in-memory history (Streamlit path where brain is per-session).
        if conversation_history is not None:
            history = conversation_history + [{"role": "user", "content": user_message}]
        else:
            self.conversation_history.append({"role": "user", "content": user_message})
            history = self.conversation_history[-20:]

        messages = [{"role": "system", "content": system_prompt}] + history[-20:]

        if tracker:
            tracker.start_stage("generate_response")
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                # Reasoning tokens count toward this cap, not just the reply
                max_completion_tokens=512,
                reasoning_effort="low",
            )
            choice = response.choices[0]
            assistant_reply = validator.validate_response((choice.message.content or "").strip())
            if not assistant_reply or choice.finish_reason == "length":
                raise ValueError(f"empty or cut-off reply (finish_reason={choice.finish_reason})")
            if conversation_history is None:
                self.conversation_history.append({"role": "assistant", "content": assistant_reply})
            if tracker:
                tracker.end_stage()
            return assistant_reply

        except Exception as e:
            print(f"LLM generation error: {e}")
            if tracker:
                tracker.end_stage(error=str(e))
            return _FALLBACK_ERRORS.get(language, _FALLBACK_ERRORS["en"])

    def process_message(self, user_message: str, financial_context: str = "",
                        language: str = None, historical_context: str = "",
                        tracker=None) -> dict:
        """
        Full pipeline: classify intent (+ detect language) → generate response.

        RAG retrieval is intent-gated: only triggered for advice and query
        intents to avoid unnecessary latency on simple actions like logging
        an expense or greeting.

        Time scope routing: the intent classifier outputs a time_scope field.
        - current_month → uses financial_context (current calendar month data)
        - historical → uses historical_context (multi-month trends & comparisons)
        For add_expense and set_budget, always uses current-month context.

        language: if provided by Whisper, it takes precedence over LLM detection.
        """
        intent_data = self.classify_intent(user_message, tracker=tracker)
        intent_name = intent_data.get("intent", "get_advice")
        time_scope = intent_data.get("time_scope", "current_month")
        print(f"  Intent: {intent_name} (confidence: {intent_data.get('confidence', 'N/A')})")
        print(f"  Time scope: {time_scope}")

        detected_language = language or intent_data.get("language", "en")
        print(f"  Language: {detected_language}")

        # Route to the correct financial context based on time_scope
        # add_expense and set_budget always use current-month context
        if intent_name in ("add_expense", "set_budget"):
            active_context = financial_context
        elif time_scope == "historical" and historical_context:
            active_context = historical_context
        else:
            active_context = financial_context

        # Intent-gated RAG: only fetch knowledge for advice/query intents
        rag_context = ""
        if intent_name in RAG_INTENTS:
            if tracker:
                tracker.start_stage("rag_retrieval")
            rag_context = self._get_rag_context(user_message)
            if tracker:
                tracker.end_stage()
            if rag_context:
                print(f"  RAG: injected knowledge context ({len(rag_context)} chars)")

        response = self.generate_response(
            user_message, active_context, detected_language, rag_context,
            tracker=tracker,
        )

        return {
            "intent": intent_data,
            "response": response,
            "language": detected_language,
        }

    def reset_conversation(self):
        self.conversation_history = []


# === Quick test ===
if __name__ == "__main__":
    brain = FinanceBrain()

    test_messages = [
        ("Hey there!", None),
        ("I spent 350 on lunch today", None),
        ("Namaste! Mera budget kya hai?", None),
        ("Maine aaj 500 rupaye khane pe kharch kiye", None),
        ("வணக்கம்! இன்று எவ்வளவு செலவு செய்தேன்?", None),
        ("Hola! ¿Cuánto gasté hoy?", None),
        ("I spent 200 on coffee", "en"),
    ]

    context = "Total spent this month: 15000. Food: 4500/5000 (90%)"

    for msg, lang in test_messages:
        print(f"\nUser: {msg}  (hint: {lang or 'auto-detect'})")
        result = brain.process_message(msg, financial_context=context, language=lang)
        print(f"FinBot: {result['response']}")
        print(f"   [Intent: {result['intent']['intent']}, Lang: {result['language']}]")
