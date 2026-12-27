# FinBot — Architecture & Design Decisions

This document explains *why* each technology was chosen and the trade-offs considered. The goal is to preserve the reasoning behind design decisions so future contributors understand not just what was built, but why.

---

## System Overview

FinBot is a voice-first, multi-user financial assistant. Every design decision is shaped by three constraints:

1. **Zero cost** — must run entirely on free tiers
2. **No GPU** — must work in a standard cloud deployment (Streamlit Community Cloud)
3. **Multilingual** — must support 20+ languages end-to-end, not just as a feature flag

---

## Component Decisions

### LLM: gpt-oss-120b via Groq

**Why Groq over OpenAI or HuggingFace Inference?**

For a voice assistant, latency is UX: a 5-second total response time is acceptable; 15 seconds is not. Groq runs models on its own LPU (Language Processing Unit) hardware, and a gpt-oss-120b call takes about 0.6s (median of 16 calls).

- OpenAI GPT-4o: fast but paid; free tier is rate-limited in ways that break demos
- HuggingFace Inference API: free but unpredictable latency (cold starts, queuing)
- Groq free tier: no cost, and the same API key covers both the LLM and Whisper

**Why gpt-oss-120b?**

Intent classification needs to handle ambiguous, multilingual, colloquial input ("spent 50 on chai" → food category). gpt-oss-120b is the largest general chat model on Groq's free tier, and it reasons before it answers. Set `GROQ_MODEL` to use a different Groq model without a code change.

**Reasoning budget:** reasoning tokens count toward `max_completion_tokens`, so the cap has to cover the reasoning as well as the answer. Both calls use `reasoning_effort="low"` and a 512-token cap. Measured calls used under 170 tokens in total.

---

### Speech-to-Text: Groq Whisper Large V3

**Why Groq-hosted Whisper over running it locally?**

Running Whisper Large V3 locally requires ~3GB VRAM. Streamlit Community Cloud has no GPU, and CPU inference is too slow for a voice-first app. Groq hosts Whisper on the same LPU infrastructure, so transcription takes about 0.8s (median) with no local compute.

**Why Large V3 over smaller Whisper models?**

For Indian languages (Tamil, Telugu, Hindi) and accented English, Large V3's accuracy is materially better than Medium or Small. Misrecognised amounts or categories produce silent data corruption — a ₹500 expense logged as ₹50 is worse than no recognition at all.

**Offline fallback:** `SpeechToTextLocal` in `voice/stt.py` uses a local Whisper model for demos without internet access. `medium` is recommended as a balance of speed and accuracy.

---

### Text-to-Speech: Microsoft Edge-TTS

**Why Edge-TTS over ElevenLabs, Google TTS, or OpenAI TTS?**

| Option | Cost | Languages |
|---|---|---|
| ElevenLabs | Paid after ~10k chars/month | Limited non-English |
| Google Cloud TTS | Paid beyond free quota | Excellent |
| OpenAI TTS | Paid | English-focused |
| Edge-TTS | **Free, no API key** | 20+ including Indian |

Edge-TTS uses Microsoft Azure's neural TTS under the hood, the same engine behind Cortana. Audio quality is good enough for a financial assistant. The deciding factor is that it requires zero API key setup — users can clone and run without any TTS credentials.

**Async generation:** `tts.py` uses `asyncio.run()` to generate the MP3 non-blocking and returns the file path to Streamlit, which plays it via `st.audio(autoplay=True)`. This avoids blocking the main thread during audio synthesis.

---

### Database & Auth: Supabase

**Why Supabase over Firebase, PlanetScale, or SQLite?**

SQLite was the original prototype storage layer. It was replaced with Supabase for three reasons:

1. **Multi-user isolation** — Supabase's Row Level Security (RLS) enforces that `SELECT * FROM expenses WHERE user_id = auth.uid()` is the only query a user can run, even if they manipulate the API. This isolation is enforced at the database layer, not the application layer.
2. **Auth included** — email/password authentication, session tokens, and JWT management are built-in. Building this on SQLite would require a separate auth service.
3. **Cloud-native** — Streamlit Community Cloud can't persist a local SQLite file across restarts. Supabase's hosted Postgres persists independently of the app's lifecycle.

**Why not PlanetScale or Neon?**

Both are strong options. Supabase was chosen because its Python SDK handles both auth session tokens and database queries in one client, reducing the number of moving parts.

---

### Frontend: Streamlit

**Why Streamlit over FastAPI + React, Gradio, or Flask?**

For a project with a one-person development team and an academic timeline, Streamlit eliminates the frontend/backend split entirely. Session state (`st.session_state`) provides the persistence layer for conversation history and user tokens without a separate state management system.

The trade-off: Streamlit reruns the entire script on every interaction. This is acceptable here because all expensive operations (LLM, STT, TTS) are external API calls that dominate wall-clock time regardless of rerender cost.

---

### Frontend (PWA): Next.js 14

**Why add a Next.js PWA alongside Streamlit?**

Streamlit reruns the entire Python script on every interaction, loads ~8MB of JavaScript, and provides no installable mobile experience. For end users on phones, the UX was suboptimal — slow loads, no home screen icon, no offline capability.

Next.js 14 was chosen for the user-facing PWA because:

1. **App Router** — file-based routing with layouts, loading states, and error boundaries built-in
2. **Static + Client rendering** — auth-gated pages render client-side, public pages pre-render at build time (87–163KB first load vs Streamlit's 8MB)
3. **PWA support** — service worker + manifest.json enables home screen installation on iOS/Android
4. **Tailwind CSS** — utility-first styling with custom design tokens (dark theme, gold accent #d9a864) matching the Streamlit reskin

**Why keep Streamlit at all?**

Streamlit retains value as an admin/debug interface:
- Debug panels with request tracing, latency percentiles, error counters
- Plotly interactive charts with hover/zoom capabilities
- `FINBOT_DEBUG=1` monitoring dashboard
- Quick prototyping for new features before they graduate to the PWA

**Architecture: dual frontend, shared backend**

```
┌──────────────────────┐     ┌──────────────────────┐
│     Next.js PWA      │     │      Streamlit       │
│ finbot-tan.vercel.app│     │ (Streamlit Cloud)    │
│   User-facing        │     │   Admin/Debug        │
└──────────┬───────────┘     └──────────┬───────────┘
           │ vercel.json                │ FINBOT_API_URL
           │ /api/v1/* rewrite         │
           └──────────┬────────────────┘
                      │
           ┌──────────▼───────────────┐
           │       FastAPI API        │
           │ finbot-api-pavv.onrender │
           │       .com               │
           └──────────┬───────────────┘
                      │
           ┌──────────▼───────────────┐
           │        Supabase          │
           │       (free tier)        │
           └──────────────────────────┘
```

Both frontends talk to the same FastAPI backend and the same Supabase database. User data is identical regardless of which frontend is used.

**Supabase client initialization pattern**

The Supabase browser client is lazy-initialized via a Proxy pattern to avoid build-time crashes during Next.js static page generation:

```typescript
export const supabase = new Proxy({} as ReturnType<typeof createBrowserClient>, {
  get(_target, prop) {
    return (getSupabase() as any)[prop];
  },
});
```

During `next build`, static pages are pre-rendered server-side where `NEXT_PUBLIC_SUPABASE_URL` may not be set. The Proxy defers actual client creation to the first property access at runtime, preventing build failures.

**API proxy pattern**

In development, `next.config.mjs` rewrites `/api/v1/*` requests to `http://localhost:8000/api/v1/*`, eliminating CORS configuration.

In production, `client/vercel.json` handles API routing at the Vercel platform level, rewriting `/api/v1/*` to the Render-hosted FastAPI backend (`https://finbot-api-pavv.onrender.com`). Platform-level rewrites were needed because `next.config.mjs` rewrites rely on `process.env.NEXT_PUBLIC_API_URL` being available at build time — if the env var is missing or misconfigured, the fallback to `localhost:8000` causes Vercel to reject the rewrite with `DNS_HOSTNAME_RESOLVED_PRIVATE`. The `vercel.json` approach hardcodes the backend URL and is resolved at the edge, bypassing this issue entirely.

---

## RAG: Retrieval-Augmented Generation

### Why RAG?

LLMs are excellent at conversation but unreliable for domain-specific financial advice. Without grounding, the model may hallucinate rules of thumb, invent tax brackets, or give advice that contradicts established personal-finance best practices. RAG anchors responses in curated, verified content.

### Architecture Decisions

**Embedding model: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`**

| Alternative | Why not |
|---|---|
| OpenAI `text-embedding-3-small` | Paid API, violates zero-cost constraint |
| `all-MiniLM-L6-v2` | English-only — FinBot is multilingual |
| `e5-large-v2` | 1024-dim, ~1.3GB — too heavy for Streamlit Cloud's limited RAM |
| `paraphrase-multilingual-MiniLM-L12-v2` | **384-dim, ~120MB, 50+ languages, CPU-friendly, zero cost** |

The multilingual capability matters because a user asking "mujhe paisa kaise bachana chahiye" (Hindi for "how should I save money") should retrieve the same saving-strategies chunks as the English equivalent. A monolingual embedding model would miss this entirely.

**Vector store: ChromaDB (persistent, local)**

| Alternative | Why not |
|---|---|
| Pinecone / Weaviate | Hosted services — free tiers have limits, adds external dependency |
| FAISS | No built-in persistence, requires manual serialization |
| PostgreSQL pgvector (Supabase) | Would work but adds embedding storage to the user-data DB, mixing concerns |
| ChromaDB | **Local persistent storage, no server, pip-installable, cosine similarity built-in** |

ChromaDB stores its data in `chroma_db/` (gitignored). On a fresh deploy, the app auto-ingests from `knowledge/` on first startup. This means `chroma_db/` is a derived artifact — the source of truth is always the markdown files.

**Knowledge base: curated markdown articles**

The knowledge base is 8 hand-written articles (~800–1500 words each) covering budgeting, saving, debt management, investing fundamentals, tax basics, insurance essentials, financial planning, and common money mistakes.

Why curated content over scraping or using a pre-existing corpus:
- **Quality control** — every claim is verified, no outdated or region-specific advice sneaks in
- **Chunk-friendly** — articles are structured with `##` headings, making section-aware chunking natural
- **Maintainable** — adding or updating a topic means editing one markdown file and re-running `python -m rag.ingest --force`
- **No licensing issues** — original content, no copyright concerns

**Chunking strategy: section-aware with overlap**

Chunks are split hierarchically: first on `##` headings (preserving topic boundaries), then on paragraph breaks, then on sentence boundaries for oversized paragraphs. Each chunk targets ~600 characters with 100 characters of overlap between consecutive chunks.

Why not fixed-size character splitting? A naive 500-char split would cut mid-sentence and mid-topic, producing chunks where the retrieved text lacks enough context to be useful. Section-aware splitting keeps each chunk semantically coherent.

**Intent-gated retrieval**

RAG is only triggered for `get_advice` and `query_balance` intents. Other intents (`add_expense`, `set_budget`, `greeting`, `goodbye`) skip retrieval entirely.

Why gate on intent:
- **Latency**: embedding + vector search adds under 100ms. Acceptable for advice, unnecessary for "I spent 500 on food"
- **Relevance** — injecting financial-planning knowledge into a simple expense-logging confirmation would confuse the LLM and produce unnecessarily long responses
- **Token budget** — retrieved chunks consume prompt tokens. Wasting them on non-advice intents reduces the space available for conversation history

### Evaluation

The RAG pipeline is evaluated with 56 test cases across 9 categories (budgeting, saving, debt, investing, tax, insurance, planning, mistakes, cross-topic). Evaluation is retrieval-only — no LLM calls required, making it free and fast to run.

| Metric | Score | Definition |
|---|---|---|
| Hit Rate | 98.2% | At least one chunk from the expected source file was retrieved |
| Topic Coverage | 85.3% | Fraction of expected keywords found in retrieved chunks |
| Mean Relevance | 0.78 | Average cosine similarity of retrieved chunks |
| MRR | 0.88 | Mean reciprocal rank of the first relevant result |

The single miss (1 of 56) is a cross-topic query where the expected sources are spread across multiple files — the retriever finds relevant content from adjacent topics instead.

---

## FastAPI Backend (API Mode)

### Why add an API layer?

Streamlit is excellent for prototyping, but it couples business logic to the UI framework. The FastAPI backend decouples them so that:

1. **Mobile/web clients** can call the same expense-tracking and chat logic via REST
2. **Horizontal scaling** becomes possible — run multiple Streamlit instances against one API server
3. **Testing** is simpler — FastAPI's `TestClient` + dependency overrides enable fast, isolated endpoint tests without mocking Streamlit's session state

### Dual-mode architecture

The migration preserves zero-downtime backward compatibility through a dual-mode design:

- **Standalone mode** (`FINBOT_API_URL` not set): Streamlit calls `ExpenseTracker`, `FinanceBrain`, etc. directly — identical to the pre-API behavior. No FastAPI process needed.
- **API mode** (`FINBOT_API_URL` set): Streamlit becomes a thin UI client. All business logic routes through `FinBotAPIClient` → FastAPI → same underlying classes.

The switch is a single environment variable. The user experience is identical in both modes.

### The contextvars bridge

The existing database classes (`ExpenseTracker`, `BudgetAnalyzer`, `ChatHistory`) rely on `st.session_state` for the Supabase access token, user ID, and timezone. FastAPI has no `st.session_state`.

Rather than rewriting the classes or adding constructor parameters (which would break the Streamlit path), three `ContextVar` instances were added to `finance/database.py`:

```python
_ctx_access_token: ContextVar[str] = ContextVar("_ctx_access_token")
_ctx_user_id: ContextVar[str] = ContextVar("_ctx_user_id")
_ctx_timezone: ContextVar[str] = ContextVar("_ctx_timezone")
```

Each helper function (`get_db()`, `get_uid()`, `now_local()`) tries the contextvar first, falls back to `st.session_state` on `LookupError`. FastAPI's dependency injection layer sets the contextvars per-request via `set_request_context()`. Streamlit never sets them, so it falls through to session state as before.

This pattern keeps both paths working with zero code duplication in the database layer.

### Dependency injection

FastAPI dependencies (`api/dependencies.py`) handle per-request setup:

| Dependency | What it does |
|---|---|
| `get_current_user` | Extracts Bearer token, validates via Supabase, returns `{id, email}` |
| `get_expense_tracker` | Sets contextvars, returns `ExpenseTracker()` |
| `get_budget_analyzer` | Sets contextvars, returns `BudgetAnalyzer()` |
| `get_chat_history` | Sets contextvars, returns `ChatHistory()` |
| `get_brain` | Returns cached `FinanceBrain` singleton |
| `get_guardrails` | Returns cached `GuardrailPipeline` singleton |

Stateless services (`FinanceBrain`, `GuardrailPipeline`) are `@lru_cache` singletons. Per-user services (`ExpenseTracker`, etc.) are created per-request with the correct user context.

### Dashboard proxy pattern

The historical dashboard UI (`dashboard/ui.py`) calls `render_historical_dashboard(tracker, analyzer)` with real `ExpenseTracker` and `BudgetAnalyzer` instances. In API mode, these classes aren't available (no direct DB access).

`TrackerProxy` and `AnalyzerProxy` implement the same method signatures but route calls through the HTTP client. The dashboard code works unchanged — it can't tell whether it's talking to a real tracker or a proxy.

Both proxies share a client-level cache (`_hist_cache`) so multiple proxy method calls for the same time range don't duplicate API requests.

---

## Data Flow Sequence

```
User speaks
  → [stt.py] transcribe_bytes()         # 0.8s (Groq Whisper)
  → [database.py] generate_context_for_llm()  # Supabase query
  → [llm.py] classify_intent()          # 0.6s (gpt-oss-120b, low temp)
  → [retriever.py] query() (advice/query intents only)  # under 0.1s (ChromaDB)
  → [llm.py] generate_response()        # 0.6s (gpt-oss-120b + RAG context)
  → [database.py] add_expense() / set_budget() / save_message()  # Supabase write
  → [tts.py] generate_file()            # 2.0s (Edge-TTS async)
  → st.audio(autoplay=True)             # browser plays response
```

**Total: about 5 seconds end-to-end.** Times are medians over 8 voice requests run from a laptop in English, Hindi, Spanish and French, and do not include database calls. Edge-TTS is the slowest stage and grows with reply length.

---

## Prompt Engineering Decisions

### Two-pass LLM architecture

FinBot makes two separate LLM calls per user message:

1. `classify_intent()`: temperature 0.1, low reasoning effort, max_completion_tokens 512, JSON output only
2. `generate_response()`: temperature 0.7, low reasoning effort, max_completion_tokens 512, natural language

**Why not one call?**

Combining both tasks into one prompt reliably produces either good intent classification *or* good conversational responses, not both simultaneously. Keeping them separate allows each call to be tuned independently (low temperature for deterministic JSON, higher temperature for natural language).

### Language handling

Language detection flows from Whisper (most reliable source, since it's trained on audio features) to the intent classifier (fallback for text input). The detected language code is threaded through the entire pipeline and injected into the advisor system prompt as `{detected_language}`. This ensures TTS voice selection, LLM response language, and Whisper transcription all operate on the same language signal.

---

## Calendar Month Scoping

### The problem

The original codebase used rolling 30-day windows for all "this month" queries (`get_total_spent(days=30)`). This caused April expenses to bleed into May totals and vice versa, producing incorrect budget tracking near month boundaries.

### The fix

All current-month queries now use strict calendar month boundaries:

```python
month_start_local()       # e.g., "2026-05-01"
next_month_start_local()  # e.g., "2026-06-01"
# Query: date >= month_start AND date < next_month_start
```

This ensures that expenses logged on April 30th never appear in May's totals, regardless of timezone. The boundary functions use the user's browser timezone (detected via `streamlit-js-eval`) so "today" and "this month" match the user's local calendar.

Budget projections now use `calendar.monthrange()` to get the actual number of days in the current month (28, 29, 30, or 31) instead of assuming 30.

### Backward compatibility

`get_total_spent(days=None)` still accepts an optional `days` parameter for rolling-window queries. When called without arguments, it returns the calendar-month total. Existing callers that passed `days=30` were updated to use the new `get_total_spent_this_month()` method.

---

## Time Scope Detection

### Why two scopes?

A user asking "how much did I spend this month?" needs current-month data. A user asking "how has my spending changed over the last 3 months?" needs historical multi-month data. Feeding current-month-only context to historical questions produces unhelpful responses; feeding multi-month data to simple expense logging wastes tokens and confuses the LLM.

### How it works

The intent classifier outputs a `time_scope` field alongside the intent:

- `current_month` (default) — "how much did I spend?", "I spent 500 on food", "set my budget to 600"
- `historical` — "compare last 3 months", "how has my spending changed?", "what did I spend in January?"

`process_message()` reads the scope and routes to the correct context generator:

| Scope | Context source | Content |
|---|---|---|
| `current_month` | `generate_context_for_llm()` | This month's totals, budget status, today's spending |
| `historical` | `generate_historical_context_for_llm()` | Multi-month summaries, month-over-month changes, category trends |

`add_expense` and `set_budget` intents always use `current_month` regardless of the classifier's output, since they are write operations against the current period.

---

## Historical Dashboard

### Architecture

The historical dashboard is a collapsible panel in the sidebar, built as a separate module (`dashboard/`) to keep `app.py` focused on the chat interface.

```
dashboard/
├── charts.py    # 5 Plotly chart functions (pure data → figure)
└── ui.py        # Streamlit layout (tabs, selectors, rendering)
```

**Data layer** reuses the historical query methods added to `ExpenseTracker` and `BudgetAnalyzer` — no new database queries were needed for the UI.

### Chart functions

| Function | Chart type | Data source |
|---|---|---|
| `monthly_spending_bar()` | Bar | `get_monthly_summary()` |
| `category_breakdown_stacked()` | Stacked bar | `get_monthly_breakdown_by_category()` |
| `spending_trend_line()` | Line + 7-day MA | `get_spending_trend()` |
| `budget_performance_heatmap()` | Heatmap | `get_historical_budget_performance()` |
| `category_trend_line()` | Line + budget ref | `get_category_trend()` |

All chart functions return `None` on empty data, allowing the UI to skip rendering gracefully. All use the shared dark theme tokens from `styles/tokens.py`.

### UI layout

Three tabs inside an `st.expander`:
1. **Overview** — monthly bar chart with month-over-month stats, 90-day daily trend with moving average
2. **Categories** — stacked breakdown + single-category drilldown with budget reference line
3. **Budget** — heatmap of budget usage percentage (category x month), color-coded green/gold/coral

A period slider (3/6/9/12 months) controls all tabs from a single control.

---

## Guardrails Architecture

### Why local regex over paid moderation APIs?

OpenAI's moderation endpoint and Google's Perspective API provide superior detection of harmful content, but both are paid or rate-limited services. The zero-cost constraint rules them out. Regex-based PII detection catches 95%+ of common patterns (credit cards, SSNs, Aadhaar, PAN, etc.) at zero cost and near-zero latency (<5ms). The trade-off is that novel or obfuscated PII patterns may slip through, but for a financial assistant the primary risk is structured data (card numbers, account numbers) which regex handles well.

### Why severity-based abuse handling?

Blocking all profanity alienates frustrated users. A user saying "this is bullshit, I overspent again" is expressing genuine frustration about their finances — blocking them would be hostile and counterproductive. The severity system distinguishes between:

- **Mild** (casual swearing) — passes through completely, no intervention
- **Moderate** (strong language) — passes through, logged for observability
- **Severe** (slurs or directed hostility at the bot) — redirected with a calm de-escalation message

This mirrors how a human financial advisor would react: ignore the language, focus on the financial need.

### Why output validation matters for a finance app

A malformed intent classification that logs a $5,000 expense instead of $50 is a data corruption bug that is invisible to the user until they check their dashboard. Pydantic models enforce type constraints (amount must be a float, intent must be a known value, category must be from the valid set) before any database write occurs. When validation fails, the system falls back to a greeting intent which triggers no database operations — a safe default.

### Pipeline ordering

```
INPUT SIDE (before LLM):                OUTPUT SIDE (after LLM):
  1. Rate limiting                        1. Intent JSON → Pydantic validation
  2. Prompt injection detection            2. Response text → markdown stripping
  3. Profanity / abuse detection
  4. Scope enforcement
  5. PII redaction
```

Input guardrails protect the LLM and database. Output guardrails protect the user. PII redaction runs last on the input side so that blocked messages (injection, abuse, scope) short-circuit before the regex scan runs — a minor performance optimization.

The critical invariant: **PII-redacted text is what gets saved to Supabase**, never the original. The raw message exists only in the current request's memory and is discarded after processing.

### Rate limiting design

In-memory sliding window using timestamp lists, keyed by session ID. Why not Redis: the zero-cost constraint prohibits external infrastructure, and in-memory storage is sufficient because limits reset on redeploy (acceptable) and aggressive abuse would trigger Streamlit Cloud's own connection limits before exhausting FinBot's rate limiter.

The rate limiter state lives in `st.session_state` so it survives Streamlit reruns within a session but resets on page refresh or redeploy.

---

## Observability

### Why structured logging over print statements?

The original codebase used `print()` for debugging. This works during development but is invisible once the app is deployed to Streamlit Cloud — there's no way to search, filter, or aggregate print output. Structured JSON logging (`observability/logger.py`) emits machine-readable entries with timestamps, log levels, and arbitrary key-value metadata, making it possible to pipe logs to any analysis tool (jq, CloudWatch, Datadog) without changing the application code.

### Per-request stage tracing

`RequestTracker` records wall-clock time for each pipeline stage (guardrails, classify_intent, context_assembly, rag_retrieval, generate_response, db_write, tts) on every request. This answers "which stage is slow?" without adding an external tracing service like Jaeger or Datadog APM.

Each stage is tracked with `start_stage()` / `end_stage()` calls. The `tracker=None` optional parameter pattern preserves full backward compatibility — callers that don't pass a tracker experience zero overhead.

### Fail-open error handling

Every pipeline stage wraps its work in try/except with a sensible fallback:

| Stage | Fallback on crash |
|---|---|
| Guardrails | Message passes through unsanitized (user not blocked by a bug) |
| Context assembly | Empty context string — LLM still responds, just without financial data |
| DB write | Error logged, response still generated (user sees confirmation even if write failed) |
| Chat history | Error logged, response still returned |
| TTS (voice) | Empty audio, text response still returned |
| LLM | Localised retry message on an API error, an empty reply, or a reply cut off at the token cap |

The design principle: a monitoring bug should never block a user from getting a response. Every `except` block calls `track_error()` which logs the error at ERROR level and increments per-stage error counters, so failures are visible in the monitoring dashboard even though they don't crash the request.

### Metrics collection

`MetricsCollector` is a thread-safe singleton with two data structures:
- **Counters** (`defaultdict(int)`) — `requests_total`, `requests_blocked`, `errors_total`, `errors_{stage}`, `http_requests`, `http_4xx`, `http_5xx`
- **Latency samples** (`deque(maxlen=1000)`) — bounded ring buffer per metric, supporting p50/p95/p99 percentile calculation

Why in-memory over Prometheus/StatsD: the zero-cost constraint prohibits external monitoring infrastructure. The 1000-sample bound keeps memory usage fixed (~8KB per metric) regardless of traffic volume.

### Log persistence

`LogStore` writes request summaries to `logs/finbot.jsonl` (one JSON object per line). This provides:
- Post-mortem debugging without needing to reproduce issues
- Query capability by request ID, intent, or time range
- Auto-rotation at 10MB to prevent unbounded disk growth
- Optional Supabase persistence (set `FINBOT_LOG_TABLE` env var) for cloud deployments where local disk is ephemeral

### Monitoring dashboard

The monitoring panel (`dashboard/monitoring.py`) renders inside the Streamlit sidebar as a collapsible expander, gated by `FINBOT_DEBUG=1`. It shows:
- Counter cards (requests, passed, blocked, errors)
- Latency percentiles (p50/p95/p99)
- Horizontal bar chart of mean stage latency
- Recent requests table with ID, intent, mode, and latency

This reuses the existing dark+gold design tokens and Plotly theme, adding zero visual complexity for production users.

### HTTP request logging middleware

`RequestLoggingMiddleware` (Starlette BaseHTTPMiddleware) logs every FastAPI request with method, path, status code, and latency as structured JSON. Health and docs endpoints are excluded to avoid noise from liveness probes. HTTP-level counters (`http_requests`, `http_4xx`, `http_5xx`) complement the pipeline-level metrics from `RequestTracker`.

### What observability does NOT do

- **No PII in logs** — only metadata (text_length, intent, mode) is logged, never message content
- **No external services** — everything runs in-process, zero cost
- **No blocking** — all logging is fail-silent; a LogStore write failure doesn't affect the request
- **No overhead on non-debug users** — the monitoring dashboard only renders when `FINBOT_DEBUG=1`

---

## What Was Deliberately Not Built

- **Streaming responses** — Streamlit's `st.write_stream()` is available, but streaming conflicts with the TTS step (you can't synthesise audio until the full response is known). A future architecture could stream text first, then generate audio for the complete response.
- **Receipt/image parsing** — vision models (GPT-4V, LLaVA) could parse receipts, but this would require a paid API or a GPU for local inference, violating the zero-cost constraint.
- **Bank integration** — Plaid and similar APIs are paid and require KYC compliance, out of scope for an academic project.
- **User-specific RAG** — the knowledge base is shared across all users (general financial advice). A future extension could embed each user's transaction history for personalised retrieval, but this raises privacy and storage scaling concerns.
- **LLM-as-judge evaluation** — the eval pipeline measures retrieval quality only. Adding LLM-based answer scoring (e.g., "was the generated advice accurate?") would require paid API calls or a local judge model, conflicting with the zero-cost constraint.
