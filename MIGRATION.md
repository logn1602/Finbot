# Migration Notes

---

# FastAPI Backend Migration

## Overview

FinBot migrated from a monolithic Streamlit app to a dual-mode architecture: FastAPI owns all business logic, Streamlit becomes a thin UI client. The standalone Streamlit mode is fully preserved — set `FINBOT_API_URL` to enable API mode, or leave it unset for the original behavior.

## New files

| File | Purpose |
|---|---|
| `api/__init__.py` | Package marker |
| `api/main.py` | FastAPI app, CORS, router registration, /health, /me |
| `api/config.py` | Pydantic BaseSettings loading .env |
| `api/dependencies.py` | Dependency injection: auth, tracker, analyzer, brain, guardrails |
| `api/client.py` | HTTP client + TrackerProxy/AnalyzerProxy for Streamlit |
| `api/middleware/__init__.py` | Package marker |
| `api/middleware/auth.py` | Supabase JWT verification |
| `api/routes/expenses.py` | 6 expense endpoints (CRUD + category + undo) |
| `api/routes/budgets.py` | 3 budget endpoints (set, overview, status) |
| `api/routes/chat.py` | Full chat pipeline endpoint |
| `api/routes/voice.py` | STT, TTS, voice conversation endpoints |
| `api/routes/dashboard.py` | Current + historical + category drilldown endpoints |
| `api/schemas/common.py` | APIResponse wrapper |
| `api/schemas/expenses.py` | Expense request/response models |
| `api/schemas/budgets.py` | Budget request/response models |
| `api/schemas/chat.py` | Chat pipeline request/response models |
| `api/schemas/voice.py` | Voice request/response models |
| `api/schemas/dashboard.py` | Dashboard response models |
| `tests/test_api.py` | 19 API endpoint tests with mocked dependencies |

## Modified files

| File | Change |
|---|---|
| `finance/database.py` | Added contextvars (`_ctx_access_token`, `_ctx_user_id`, `_ctx_timezone`) with `LookupError` fallback to `st.session_state` — enables FastAPI per-request state without breaking Streamlit |
| `app.py` | Dual-mode: `FINBOT_API_URL` set → API client mode, unset → standalone. Split `process_user_input()` into `_process_via_api()` and `_process_standalone()` |
| `api/middleware/auth.py` | Deferred supabase import to avoid collection-time failures in tests |
| `requirements.txt` | Added: fastapi, uvicorn, httpx, python-multipart, pydantic-settings |
| `Dockerfile` | `ENTRYPOINT` → `CMD`, added `EXPOSE 8000` |
| `docker-compose.yml` | Added `api` and `web` services with `api` profile |
| `.github/workflows/ci.yml` | Added `tests/test_api.py` to pytest command |

## How to run

```bash
# Standalone (unchanged — no API server needed)
streamlit run app.py

# API mode
uvicorn api.main:app --host 0.0.0.0 --port 8000   # Terminal 1
set FINBOT_API_URL=http://localhost:8000            # Terminal 2 (Windows)
streamlit run app.py

# Docker — standalone
docker compose up

# Docker — API mode
docker compose --profile api up api web

# Swagger docs (API mode only)
# http://localhost:8000/docs
```

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service health check |
| GET | `/api/v1/me` | Current authenticated user |
| POST | `/api/v1/chat` | Full chat pipeline |
| POST | `/api/v1/expenses` | Log an expense |
| GET | `/api/v1/expenses` | List current month expenses |
| GET | `/api/v1/expenses/today` | Today's expenses |
| GET | `/api/v1/expenses/monthly-total` | Current month total |
| GET | `/api/v1/expenses/by-category` | Spending by category |
| DELETE | `/api/v1/expenses/last` | Undo last expense |
| PUT | `/api/v1/budgets` | Set category budget |
| GET | `/api/v1/budgets` | Budget overview |
| GET | `/api/v1/budgets/status` | Per-category budget status |
| POST | `/api/v1/voice/transcribe` | Speech-to-text |
| POST | `/api/v1/voice/synthesize` | Text-to-speech |
| POST | `/api/v1/voice/converse` | Full voice conversation |
| GET | `/api/v1/dashboard/current` | Current month dashboard data |
| GET | `/api/v1/dashboard/historical` | Multi-month analytics |
| GET | `/api/v1/dashboard/category/{cat}` | Category drilldown |

## Breaking changes

None. The standalone Streamlit mode is completely unchanged. API mode is opt-in via `FINBOT_API_URL`.

## Invariants preserved

- PII redaction before any database write (both modes)
- All 156 existing tests pass unchanged
- Row-level security via Supabase auth tokens
- Zero-cost stack (no new paid services)

---

# Premium Dark Reskin

## What changed

### New files
| File | Purpose |
|---|---|
| `styles/__init__.py` | Package marker |
| `styles/tokens.py` | Design token constants (colours, imported by app and styles.py) |
| `styles/styles.py` | `get_global_css()` — full CSS block injected at app start |
| `styles/plotly_theme.py` | Shared Plotly layout helpers (sparkline, trend, donut) |
| `.streamlit/config.toml` | Streamlit theme config (dark base, gold primary) |
| `MIGRATION.md` | This file |

### Modified files

#### `app.py` (major rewrite)
- CSS now loaded from `styles/styles.py` via `get_global_css()` instead of inline
- Expense confirmation flow **removed**. Expenses log immediately (optimistic write). An undo toast with a 1-click "Undo" button appears instead.
- `pending_expense` session state key **removed**. Replaced with `undo_expense`.
- Chat messages rendered as custom HTML bubbles (`.fb-bubble-bot` / `.fb-bubble-user`) instead of `st.chat_message`. User messages show a language pill when non-English.
- Hero stats area: three columns — monthly total with 30-day sparkline, today total, budget-left indicator with colour coding.
- Category breakdown table injected as a bot message on first render (and on demand via "📋 Show breakdown" chip). Removed from sidebar.
- Sidebar simplified to: logo, email, month total, today total, 7-day sparkline, sign-out button.
- Suggestion chips styled as pill buttons using `data-testid="fb-chip"` wrapper.
- Mic recorder wrapped in `data-testid="fb-mic-recorder"` for CSS targeting; start button styled gold, stop button styled coral with pulse animation.
- `_dispatch()` helper centralises message appending + audio queuing + rerun.
- Latency display hidden behind `FINBOT_DEBUG=1` env variable.

#### `brain/llm.py`
- `ADVISOR_PROMPT` updated: added rule prohibiting markdown formatting (no `**`, backticks, `#` headers, bullet points). LLM must write plain sentences only.

#### `finance/database.py`
- `ExpenseTracker.undo_last_expense()` added: deletes the most recently inserted expense for the current user, returns the deleted record (or `None` if nothing to undo).

#### `tests/test_database.py`
- `TestUndoLastExpense` — two tests covering the happy path and the empty case, both using mocked Supabase.
- `TestStripMarkdown` — six tests covering all markdown stripping cases.

---

## How to run after pulling

```bash
cd "C:\Finance Voice Assistant"
venv\Scripts\activate
pip install -r requirements.txt   # no new packages added
streamlit run app.py
```

To see latency metrics in the UI:

```bash
set FINBOT_DEBUG=1 && streamlit run app.py     # Windows
FINBOT_DEBUG=1 streamlit run app.py            # macOS/Linux
```

## Breaking changes
- `st.session_state.pending_expense` no longer exists. Any external code referencing it must switch to `undo_expense`.
- The "Shall I log that? ✅/❌" confirmation message will no longer appear for users who have it in their chat history (loaded from Supabase). It will render as a plain bot bubble — harmless, but visually slightly off-theme.

---

# Observability & Logging

## Overview

Full request lifecycle observability: structured JSON logging, per-request stage tracing, in-memory metrics with latency percentiles, JSONL log persistence, error tracking with fail-open fallbacks, HTTP request logging middleware, and a monitoring dashboard.

## New files

| File | Purpose |
|---|---|
| `observability/__init__.py` | Package exports |
| `observability/logger.py` | `JSONFormatter` + `get_logger()` — structured JSON to stderr |
| `observability/metrics.py` | `MetricsCollector` singleton — thread-safe counters + bounded latency deques (1000 samples) |
| `observability/tracker.py` | `RequestTracker` — per-request stage timing with `start_stage`/`end_stage`, auto-persists to LogStore |
| `observability/store.py` | `LogStore` — JSONL file persistence with 10MB rotation + optional Supabase table |
| `observability/errors.py` | `track_error()` — structured error logging + per-stage counter increment |
| `api/middleware/logging.py` | `RequestLoggingMiddleware` — HTTP request/response logging (method, path, status, latency) |
| `api/routes/metrics.py` | `/api/v1/observability/metrics` and `/api/v1/observability/logs` endpoints |
| `dashboard/monitoring.py` | Streamlit monitoring panel (counters, latency percentiles, stage bars, recent requests) |
| `tests/test_observability.py` | 43 tests covering all observability components |

## Modified files

| File | Change |
|---|---|
| `brain/llm.py` | Added `tracker=None` to `classify_intent()`, `generate_response()`, `process_message()` — wraps LLM calls and RAG retrieval with stage tracking |
| `guardrails/pipeline.py` | Added `tracker=None` to `check_input()`, fail-open top-level try/except (crash lets message through) |
| `app.py` | `_process_standalone()` creates `RequestTracker`, passes through all stages, logs summary. Fail-open wrapping on context_assembly, db_write, chat_history. Monitoring dashboard injected in sidebar behind `FINBOT_DEBUG=1` |
| `api/routes/chat.py` | Same tracker/metrics/fail-open instrumentation for API chat endpoint |
| `api/routes/voice.py` | Same instrumentation + STT/TTS stage tracking for voice endpoint |
| `api/main.py` | Registered `RequestLoggingMiddleware` and metrics router |
| `tests/test_api.py` | Updated `MockBrain` to accept `tracker=None` parameter |
| `.github/workflows/ci.yml` | Added `tests/test_observability.py` to pytest command |
| `.gitignore` | Added `logs/` entry |

## New API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/observability/metrics` | Live snapshot — uptime, counters, latency percentiles |
| GET | `/api/v1/observability/logs` | Recent request logs (filterable by `request_id`, `intent`, `since`, `limit`) |

Both need the `FINBOT_ADMIN_TOKEN` value in the `X-Admin-Token` header.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `FINBOT_DEBUG` | `0` | Set to `1` to show monitoring dashboard and latency metrics in the UI |
| `FINBOT_ADMIN_TOKEN` | (none) | Secret for the metrics and logs endpoints. They refuse everyone while it is unset |
| `FINBOT_LOG_DIR` | `logs` | Directory for JSONL log files |
| `FINBOT_LOG_TABLE` | (none) | Supabase table name for log persistence — leave unset to skip |

## How to run

```bash
# Standard (observability runs silently in background, logs to logs/finbot.jsonl)
streamlit run app.py

# With monitoring dashboard visible
set FINBOT_DEBUG=1 && streamlit run app.py     # Windows
FINBOT_DEBUG=1 streamlit run app.py            # macOS/Linux

# Query metrics via API
curl -H "X-Admin-Token: $FINBOT_ADMIN_TOKEN" http://localhost:8000/api/v1/observability/metrics
curl -H "X-Admin-Token: $FINBOT_ADMIN_TOKEN" "http://localhost:8000/api/v1/observability/logs?limit=10&intent=add_expense"
```

## Breaking changes

None. All new parameters use `tracker=None` default — existing callers are unaffected. No new pip dependencies (stdlib only).

---

# Next.js PWA Frontend

## Overview

Added a full Next.js 14 PWA frontend in `client/` as the user-facing interface. Streamlit remains as the admin/debug frontend. Both frontends connect to the same FastAPI backend and Supabase database.

## New files

### Client directory (`client/`)

| Directory/File | Purpose |
|---|---|
| `client/package.json` | Dependencies: next@14, react@18, @supabase/ssr, tailwindcss, typescript |
| `client/next.config.mjs` | API proxy rewrites (`/api/v1/*` → FastAPI backend), SW cache headers |
| `client/tailwind.config.ts` | FinBot design tokens (dark theme, gold accent, custom keyframes) |
| `client/postcss.config.mjs` | PostCSS with Tailwind + Autoprefixer |
| `client/tsconfig.json` | TypeScript config with path aliases (`@/` → `src/`) |
| `client/.env.example` | Template for required environment variables |
| `client/.gitignore` | Excludes node_modules/, .next/, .env.local |
| `client/vercel.json` | Vercel platform-level rewrites — proxies `/api/v1/*` and `/health` to the Render-hosted FastAPI backend |

### App pages (`client/src/app/`)

| File | Purpose |
|---|---|
| `layout.tsx` | Root layout — fonts (Fraunces, Inter, JetBrains Mono), metadata, PWA tags |
| `page.tsx` | Root redirect → `/chat` |
| `globals.css` | CSS custom properties, Tailwind directives, scrollbar styling |
| `ServiceWorkerRegistration.tsx` | Registers `/sw.js` on mount |
| `(auth)/layout.tsx` | Auth layout — redirects to `/chat` if already authenticated |
| `(auth)/login/page.tsx` | Email/password sign-in form |
| `(auth)/signup/page.tsx` | Email/password sign-up form |
| `(app)/layout.tsx` | App layout — auth guard, sticky FinBot header, bottom nav, max-width container |
| `(app)/chat/page.tsx` | Chat page — message list, text input, voice button, suggestion chips |
| `(app)/dashboard/page.tsx` | Dashboard — stat cards, budget ring, category bars, sparkline, insights |
| `(app)/settings/page.tsx` | Settings — profile, budget editor, sign out |

### Components (`client/src/components/`)

| Directory | Components |
|---|---|
| `chat/` | MessageBubble, MessageList, ChatInput, VoiceButton, SuggestionChips, TypingIndicator |
| `dashboard/` | StatCard, BudgetRing, CategoryBars, SparklineTrend |
| `settings/` | ProfileSection, BudgetEditor |
| `ui/` | Button, Input, Card, Badge, Spinner, BottomNav, Toast |

### Hooks (`client/src/hooks/`)

| Hook | Purpose |
|---|---|
| `useAuth.ts` | Reads AuthContext — user, session, isLoading, isAuthenticated |
| `useChat.ts` | Message state with localStorage persistence, sendMessage via API |
| `useVoice.ts` | MediaRecorder recording, converse API call, audio playback |
| `useDashboard.ts` | Fetches current dashboard, auto-refreshes on tab visibility |
| `useBudgets.ts` | Budget CRUD with API client |
| `useExpenses.ts` | Expense operations with API client |

### Libraries (`client/src/lib/`)

| File | Purpose |
|---|---|
| `api-client.ts` | ApiClient singleton — Bearer auth, 18 endpoint methods |
| `supabase.ts` | Lazy-initialized Supabase client via Proxy pattern |
| `auth.ts` | signIn, signUp, signOut, getSession wrappers |
| `audio.ts` | createAudioRecorder (MediaRecorder API) + playAudioFromBase64 |
| `constants.ts` | CATEGORIES, SUGGESTION_CHIPS, CATEGORY_ICONS |
| `utils.ts` | formatCurrency, formatDate, getCategoryIcon, cn() |

### Providers (`client/src/providers/`)

| File | Purpose |
|---|---|
| `AuthProvider.tsx` | Auth context with onAuthStateChange, syncs token to ApiClient |
| `ToastProvider.tsx` | Toast notification queue with auto-dismiss |
| `Providers.tsx` | Composite wrapper (Auth + Toast) |

### Public assets (`client/public/`)

| File | Purpose |
|---|---|
| `manifest.json` | PWA manifest (standalone, dark theme, app icons) |
| `sw.js` | Service worker — network-first for API, cache-first for static assets |

## Modified backend files

| File | Change |
|---|---|
| `api/schemas/voice.py` | Added `user_text: str` field to `ConverseResponse` — returns the user's transcribed speech alongside the bot's reply |
| `api/routes/voice.py` | Included `user_text=user_text` in both ConverseResponse constructions (normal path and blocked path) |

## Design decisions

- **Tailwind design tokens** match the existing Streamlit reskin: `bg: #0a0a0b`, `surface: #16161a`, `accent: #d9a864`
- **Three typefaces**: Fraunces (display), Inter (body), JetBrains Mono (numbers) via next/font/google
- **Mobile-first responsive** with `max-w-lg` container (~512px) centered on desktop
- **Sticky header** with frosted glass blur effect (`backdrop-blur-md`) across all pages
- **Bottom navigation** with 3 tabs (Chat, Dashboard, Settings) using SVG icons
- **Chat messages anchor to bottom** (flex-col justify-end) like WhatsApp/iMessage
- **Category bars sorted by spending** (highest first) instead of alphabetical
- **Null-safety guards** on all API response arrays to prevent crashes during loading states
- **`vercel.json` for production API routing** — `next.config.mjs` rewrites depend on `NEXT_PUBLIC_API_URL` being available at build time; if misconfigured, the fallback to `localhost:8000` triggers Vercel's `DNS_HOSTNAME_RESOLVED_PRIVATE` rejection. `vercel.json` hardcodes the Render backend URL at the platform level, bypassing this issue.

## How to run

### Local development

```bash
# Terminal 1 — FastAPI backend
cd "C:\Finance Voice Assistant"
venv\Scripts\activate
uvicorn api.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Next.js frontend
cd client
cp .env.example .env.local    # fill in Supabase credentials
npm install
npm run dev
# Opens at http://localhost:3000
```

### Production deployment

| Service | URL | Platform |
|---|---|---|
| Next.js PWA | [finbot-tan.vercel.app](https://finbot-tan.vercel.app) | Vercel (free) |
| FastAPI Backend | [finbot-api-pavv.onrender.com](https://finbot-api-pavv.onrender.com) | Render (free) |
| Streamlit Admin | [finbot-ubucudqttyqsz37bbxqjan.streamlit.app](https://finbot-ubucudqttyqsz37bbxqjan.streamlit.app) | Streamlit Cloud (free) |
| Database / Auth | Supabase | Supabase (free) |

Every `git push` to `main` triggers automatic redeployment on both Vercel and Render. Render free tier spins down after 15 minutes of inactivity — first request after idle takes ~30–60 seconds to cold start.

## Breaking changes

None. The Streamlit frontend is completely unchanged. The `user_text` addition to `ConverseResponse` is backward-compatible — existing callers that don't read the field are unaffected.
