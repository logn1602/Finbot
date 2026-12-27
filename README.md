# FinBot — AI Voice Financial Assistant

> Say *"I spent ₹450 on food"* → FinBot logs it, checks your budget, and talks back. In your language.

[![CI](https://github.com/logn1602/Finbot/actions/workflows/ci.yml/badge.svg)](https://github.com/logn1602/Finbot/actions/workflows/ci.yml)
[![Docker](https://github.com/logn1602/Finbot/actions/workflows/docker.yml/badge.svg)](https://github.com/logn1602/Finbot/actions/workflows/docker.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![Next.js](https://img.shields.io/badge/PWA-Next.js_14-000000?style=flat&logo=next.js&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-gpt--oss--120b_via_Groq-F55036?style=flat)
![Whisper](https://img.shields.io/badge/STT-Whisper_Large_V3-412991?style=flat)
![Supabase](https://img.shields.io/badge/DB-Supabase-3ECF8E?style=flat&logo=supabase&logoColor=white)
![Edge-TTS](https://img.shields.io/badge/TTS-Edge--TTS-0078D4?style=flat&logo=microsoft&logoColor=white)
![Cost](https://img.shields.io/badge/Cost-%240%2Fmonth-brightgreen?style=flat)

🔗 **[Try the Live App](https://finbot-tan.vercel.app)** (Next.js PWA) · **[Streamlit Admin](https://finbot-ubucudqttyqsz37bbxqjan.streamlit.app)** · **[API Docs](https://finbot-api-pavv.onrender.com/docs)**

<!-- 🎬 Add demo GIF here -->

---

## Architecture

```mermaid
flowchart TD
    A([🎤 Voice Input\nBrowser Mic]) -->|audio bytes| B[Groq Whisper Large V3\nSpeech-to-Text + Language Detection]
    K([⌨️ Text Input\nChat Interface]) --> D

    B -->|text + detected language| D

    subgraph brain ["🧠 FinanceBrain: gpt-oss-120b via Groq"]
        D[Intent Classifier\nEntity Extractor]
        R[Response Generator]
        D -->|intent + entities + language| R
    end

    subgraph rag [📚 RAG Pipeline]
        KB[Knowledge Base\n8 Curated Articles]
        EMB[Sentence-Transformers\nMultilingual MiniLM]
        VDB[(ChromaDB\nVector Store)]
        KB -->|chunked + embedded| VDB
        EMB -->|384-dim vectors| VDB
    end

    subgraph db [🗄️ Supabase]
        G[(Expenses)]
        H[(Budgets)]
        I[(Chat History)]
    end

    D -->|advice / query intent| VDB
    VDB -->|relevant knowledge chunks| R
    H -->|monthly budget context| R
    G -->|spending snapshot| R
    R -->|add_expense| G
    R -->|set_budget| H
    R -->|save turn| I

    R -->|text response| J[Edge-TTS\nText-to-Speech\n20+ Language Voices]
    R --> L[📊 Streamlit Admin Dashboard\nSpending Trends · Budget Bars · Smart Insights]
    R --> N[📱 Next.js PWA\nChat · Dashboard · Settings]

    J --> M([🔊 Audio Response\nin User's Language])
```

---

## How It Works

1. **Speak or type** — the browser mic captures your voice, or you type directly
2. **Whisper transcribes** — Groq's Whisper Large V3 converts speech to text and detects your language automatically
3. **The LLM reasons**: gpt-oss-120b classifies your intent, extracts entities (amount, category, date), and loads your live financial context from Supabase
4. **RAG enhances** — for advice and query intents, relevant personal-finance knowledge is retrieved from a local ChromaDB vector store and injected into the prompt
5. **Action is taken** — expense logged / budget updated / advice generated
5. **You hear the response** — Edge-TTS synthesises audio in your detected language and plays it back

**End-to-end latency: about 5 seconds** (median of 8 voice requests, measured locally without database calls)

---

## Features

| Feature | Detail |
|---|---|
| 🎤 Voice-first UX | Speak naturally — no forms, no dropdowns |
| 🌍 20+ Languages | Auto-detects Hindi, Tamil, Spanish, French, Japanese, and more — responds in kind |
| 🧠 Intent Engine | Classifies: `add_expense` · `query_balance` · `get_advice` · `set_budget` · `greeting` with automatic `time_scope` detection (current month vs historical) |
| 📚 RAG Knowledge | Retrieves curated personal-finance advice (budgeting, saving, debt, investing, tax, insurance) via ChromaDB — intent-gated so only advice/query intents pay the retrieval cost |
| 📊 Live Dashboard | Spending trends (7-day), category breakdown donut chart, budget progress bars |
| 📈 Historical Dashboard | Multi-month spending trends, category breakdowns, budget performance heatmap — all in a collapsible sidebar panel with 3/6/9/12 month period selector |
| ⚠️ Budget Alerts | Flags categories as `OVER` / `WARNING` / `ON TRACK` with calendar-month projections |
| 💬 Conversation Memory | Retains last 20 messages for coherent multi-turn dialogue |
| 🔒 Multi-user Auth | Supabase authentication with row-level security — every query is scoped to the logged-in user |
| 🛡️ Safety & Guardrails | PII auto-redaction, prompt injection defense, scope enforcement, abuse handling, output validation, rate limiting — all local regex, zero cost, <50ms |
| 📡 Observability | Structured JSON logging, per-request stage tracing, latency percentiles (p50/p95/p99), error tracking with fail-open fallbacks, JSONL log persistence, monitoring dashboard (behind `FINBOT_DEBUG=1`) |
| 📱 Installable PWA | Next.js 14 mobile-first app — installable on phone home screens, offline-ready service worker, 87KB first load |
| 💸 Zero Cost | Groq (free) + Supabase (free) + Edge-TTS (free) + Streamlit Cloud (free) + Vercel (free) + Render (free) |

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Frontend (Admin) | Streamlit | Session state, mic recorder, Plotly charts, debug panels — admin/debug only |
| Frontend (PWA) | Next.js 14 + Tailwind | Mobile-first installable PWA — chat, dashboard, settings — deployed on Vercel |
| API | FastAPI | Optional REST backend — OpenAPI docs, dependency injection, async-ready, zero-config Swagger |
| LLM | gpt-oss-120b via Groq | Open-weight reasoning model on Groq's free tier, about 0.6 seconds per call (median, measured locally) |
| Speech-to-Text | Groq Whisper Large V3 | 90+ language support on the same Groq key — no extra API or GPU required |
| Text-to-Speech | Microsoft Edge-TTS | No API key needed, 20+ language-matched neural voices, async |
| Auth + Database | Supabase | Row-level security enforces user data isolation at the DB layer, not in app code |
| RAG Embeddings | sentence-transformers (MiniLM-L12-v2) | 384-dim multilingual embeddings, CPU-only, zero cost — supports 50+ languages |
| Vector Store | ChromaDB | Persistent local vector DB — no server, auto-ingests on first startup |
| Visualisation | Plotly + Pandas | Interactive charts without adding a separate frontend framework |

> **Total cost to run: $0** — every layer runs on free tiers, no GPU required.

---

## Project Structure

```
Finbot/
├── app.py                     # Streamlit UI + pipeline orchestration (dual-mode: standalone or API client)
├── client/                    # Next.js 14 PWA frontend (user-facing)
│   ├── src/
│   │   ├── app/               # App router pages (chat, dashboard, settings, auth)
│   │   ├── components/        # UI components (chat, dashboard, settings, ui)
│   │   ├── hooks/             # React hooks (useChat, useVoice, useDashboard, etc.)
│   │   ├── lib/               # API client, Supabase, auth, audio, utils
│   │   ├── providers/         # Auth + Toast context providers
│   │   └── types/             # TypeScript types (api, chat, dashboard)
│   ├── public/                # PWA manifest, service worker, icons
│   ├── tailwind.config.ts     # Design tokens (dark theme, gold accent)
│   ├── vercel.json            # Vercel platform rewrites (API proxy to Render backend)
│   └── next.config.mjs        # API proxy rewrites for local development
├── api/                       # FastAPI backend (optional — enables API mode)
│   ├── main.py                # FastAPI app, CORS, router registration, /health
│   ├── config.py              # Pydantic BaseSettings loading .env
│   ├── dependencies.py        # Dependency injection: auth, tracker, analyzer, brain, guardrails
│   ├── client.py              # HTTP client for Streamlit → FastAPI communication
│   ├── middleware/
│   │   ├── auth.py            # Supabase JWT token verification
│   │   └── logging.py         # HTTP request logging middleware (method, path, status, latency)
│   ├── routes/
│   │   ├── expenses.py        # CRUD for expenses (6 endpoints)
│   │   ├── budgets.py         # Budget management (3 endpoints)
│   │   ├── chat.py            # Full chat pipeline (1 endpoint)
│   │   ├── voice.py           # STT, TTS, voice conversation (3 endpoints)
│   │   ├── dashboard.py       # Current + historical dashboard data (3 endpoints)
│   │   └── metrics.py         # Live metrics + log query endpoints (2 endpoints)
│   └── schemas/               # Pydantic request/response models with Swagger examples
│       ├── common.py          # APIResponse wrapper
│       ├── expenses.py        # ExpenseRequest, ExpenseDetail, CategorySummary
│       ├── budgets.py         # BudgetRequest, BudgetDetail, BudgetOverview
│       ├── chat.py            # ChatRequest, ChatResponse, GuardrailReport, RAGDetail
│       ├── voice.py           # STTResponse, TTSRequest, ConverseResponse
│       └── dashboard.py       # CurrentDashboard, HistoricalDashboard, CategoryDrilldown
├── auth/
│   └── auth.py                # Supabase login, signup, session, default budget seeding
├── brain/
│   └── llm.py                 # Intent classification, entity extraction, RAG-augmented response
├── finance/
│   └── database.py            # ExpenseTracker, BudgetAnalyzer, ChatHistory — Supabase queries
├── voice/
│   ├── stt.py                 # Speech-to-text (Groq Whisper + local offline fallback)
│   └── tts.py                 # Text-to-speech (Edge-TTS, async, 20+ language voices)
├── guardrails/                # Safety & guardrails layer
│   ├── pipeline.py            # Orchestrates all input/output checks in sequence
│   ├── pii.py                 # PII detection & redaction (9 pattern types, span-based)
│   ├── input_validator.py     # Prompt injection defense + profanity/abuse handling
│   ├── output_validator.py    # Pydantic validation for intent JSON + response cleanup
│   ├── scope.py               # Off-topic detection with finance keyword allowlist
│   └── rate_limiter.py        # Per-session sliding-window rate limiting
├── observability/             # Structured logging, metrics, and request tracing
│   ├── logger.py              # JSONFormatter + get_logger() — structured JSON to stderr
│   ├── metrics.py             # MetricsCollector singleton — thread-safe counters + latency deques
│   ├── tracker.py             # RequestTracker — per-request stage timing with start/end
│   ├── store.py               # LogStore — JSONL file persistence + optional Supabase
│   └── errors.py              # track_error() — fail-open error logging + counter increment
├── dashboard/                 # Historical spending dashboard + monitoring
│   ├── charts.py              # 5 Plotly chart functions (bar, stacked, trend, heatmap, drilldown)
│   ├── ui.py                  # Streamlit UI — 3-tab collapsible panel with period selector
│   └── monitoring.py          # Observability dashboard (counters, latency, recent requests)
├── knowledge/                 # Curated personal-finance knowledge base (8 articles)
├── rag/                       # RAG pipeline
│   ├── embeddings.py          # Multilingual MiniLM embedding model (384-dim, CPU)
│   ├── retriever.py           # ChromaDB-backed retriever with cosine similarity
│   └── ingest.py              # Markdown chunking + ingestion (CLI + programmatic)
├── evals/                     # RAG evaluation pipeline
│   ├── test_cases.json        # 56 test cases across 9 categories
│   └── run_eval.py            # Hit rate, topic coverage, MRR, mean score metrics
├── tests/
│   ├── test_api.py            # API endpoint tests — 19 tests with mocked dependencies
│   ├── test_database.py       # Financial context generation tests
│   ├── test_rag.py            # Embedding, retriever, chunking, ingestion tests (25 tests)
│   ├── test_historical.py     # Month scoping, historical queries, time scope, charts (41 tests)
│   ├── test_guardrails.py     # PII, output validation, scope, injection, abuse, rate limiting (80 tests)
│   └── test_observability.py  # Logger, metrics, tracker, store, errors, middleware, fail-open, admin token (71 tests)
└── ARCHITECTURE.md            # Design decisions and trade-off rationale
```

---

## Quick Start

**Prerequisites:** Python 3.10+, a free [Groq API key](https://console.groq.com), a free [Supabase project](https://supabase.com)

```bash
git clone https://github.com/logn1602/Finbot.git
cd Finbot
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file:

```env
GROQ_API_KEY=your_groq_api_key
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_supabase_anon_key
# Optional: Groq chat model to use (default shown)
GROQ_MODEL=openai/gpt-oss-120b
# Optional: secret for the API's metrics and logs endpoints, which refuse everyone while it is unset
# Make one with: python -c "import secrets; print(secrets.token_urlsafe(32))"
# FINBOT_ADMIN_TOKEN=
```

```bash
# (Optional) Pre-ingest the knowledge base — or let the app auto-ingest on first launch
python -m rag.ingest

streamlit run app.py
# Opens at http://localhost:8501
```

### API Mode (FastAPI backend)

FinBot supports a dual-mode architecture. By default, Streamlit runs everything in-process. Set `FINBOT_API_URL` to split into a FastAPI backend + Streamlit thin client:

```bash
# Terminal 1 — start the API server
uvicorn api.main:app --host 0.0.0.0 --port 8000
# Swagger docs at http://localhost:8000/docs

# Terminal 2 — start Streamlit pointing to the API
set FINBOT_API_URL=http://localhost:8000
streamlit run app.py
```

Or with Docker Compose:

```bash
# Standalone (default — same as before)
docker compose up

# API mode (FastAPI + Streamlit as separate containers)
docker compose --profile api up api web
```

The user experience is identical in both modes. API mode enables horizontal scaling, mobile clients, and third-party integrations via the REST API.

### Deploy to Streamlit Cloud (free)

1. Fork this repo
2. Go to [share.streamlit.io](https://share.streamlit.io) → connect your GitHub
3. Set main file to `app.py`
4. Under **Advanced settings → Secrets**, add:
```toml
GROQ_API_KEY = "your_groq_api_key"
SUPABASE_URL = "https://your-project.supabase.co"
SUPABASE_ANON_KEY = "your_supabase_anon_key"
```
5. Click **Deploy** — live in under 2 minutes

### Next.js PWA (local development)

```bash
# Terminal 1 — FastAPI backend
uvicorn api.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Next.js frontend
cd client
cp .env.example .env.local    # then fill in your Supabase credentials
npm install
npm run dev
# Opens at http://localhost:3000
```

The PWA proxies API calls to the FastAPI backend via `next.config.mjs` rewrites — no CORS configuration needed for local development.

### Deploy FastAPI to Render (free)

1. Go to [render.com](https://render.com) → **New Web Service** → connect your GitHub repo
2. Set **Root Directory** to `.` (repo root)
3. Set **Build Command** to `pip install -r requirements.txt`
4. Set **Start Command** to `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables: `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`. To read `/api/v1/observability/metrics` and `/api/v1/observability/logs`, also set `FINBOT_ADMIN_TOKEN` to a long random value and send it in the `X-Admin-Token` header
6. Click **Deploy** — your backend URL will be `https://<your-service>.onrender.com`
7. Verify: visit `https://<your-service>.onrender.com/health` → should return `{"status":"ok"}`

> **Note:** Render free tier spins down after 15 minutes of inactivity. First request after idle takes ~30–60 seconds to cold start, then responds normally.

### Deploy Next.js to Vercel (free)

1. Go to [vercel.com](https://vercel.com) → Import your repo
2. Set **Framework Preset** to `Next.js`
3. Set **Root Directory** to `client`
4. Add environment variables:
   - `NEXT_PUBLIC_API_URL` = your Render backend URL (e.g., `https://finbot-api-pavv.onrender.com`)
   - `NEXT_PUBLIC_SUPABASE_URL` = your Supabase project URL
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY` = your Supabase anon key
5. Click **Deploy** — live in under 2 minutes

API routing in production is handled by `client/vercel.json`, which rewrites `/api/v1/*` requests to the Render backend at the Vercel platform level. The `next.config.mjs` rewrites are used for local development only.

### Live Deployment

| Service | URL | Platform |
|---|---|---|
| 🌐 Next.js PWA | [finbot-tan.vercel.app](https://finbot-tan.vercel.app) | Vercel (free) |
| ⚡ FastAPI Backend | [finbot-api-pavv.onrender.com](https://finbot-api-pavv.onrender.com) | Render (free) |
| 📊 Streamlit Admin | [finbot-ubucudqttyqsz37bbxqjan.streamlit.app](https://finbot-ubucudqttyqsz37bbxqjan.streamlit.app) | Streamlit Cloud (free) |
| 🗄️ Database / Auth | Supabase | Supabase (free) |

Every `git push` to `main` triggers automatic redeployment on both Vercel and Render.

---

## Sample Interactions

```
You:    "I spent 200 on groceries today"
FinBot: "Logged $200 under Food. You've used 65% of your monthly food budget — $800 remaining."

You:    "Mujhe apna is mahine ka kharcha batao"   ← Hindi
FinBot: "Is mahine aapne $420 kharch kiye hain — sabse zyada Transport mein $150."

You:    "Am I overspending?"
FinBot: "Entertainment is at 112% of budget. Every other category is on track for the month."

You:    "set my food budget to 600"
FinBot: "Done! Food budget updated to $600. You've spent $420 so far — $180 left this month."
```

---

## Supported Languages

English · Hindi · Tamil · Telugu · Bengali · Marathi · Gujarati · Kannada · Malayalam · Punjabi · Urdu · Spanish · French · German · Chinese · Japanese · Korean · Arabic · Portuguese · Russian · Italian

Language is **auto-detected** from your voice or text — no manual selection needed.

---

## Dashboard Features

### Current Month (sidebar — always visible)
- **Monthly / daily spending totals** with real-time updates
- **Budget progress bars** with ON TRACK / WARNING / OVER badges
- **Category breakdown** donut chart
- **7-day spending trend** line chart
- **Smart insights** — overspending alerts, spending spikes, top category callouts

### Historical Dashboard (sidebar — collapsible)
- **Monthly spending bar chart** with current month highlighted
- **Daily spending trend** over 90 days with 7-day moving average
- **Category breakdown** stacked bar chart across months
- **Category drilldown** — select any category to see its monthly trend vs budget limit
- **Budget performance heatmap** — category x month grid color-coded by budget usage %
- **Period selector** — toggle between 3, 6, 9, or 12 months of history

### PWA Dashboard (Next.js)
- **Stat cards** — month total + today total at a glance
- **Budget donut ring** — overall budget usage percentage with SVG animation
- **Category bars** — sorted by spending, with progress bars and OK/WARNING/OVER badges
- **7-day sparkline** — SVG trend line with fill area
- **Insights** — auto-generated spending insights with accent-bordered cards

---

## RAG: Knowledge-Augmented Advice

FinBot uses Retrieval-Augmented Generation (RAG) to ground its financial advice in curated, accurate content rather than relying solely on the LLM's training data.

**How it works:**

1. Eight personal-finance articles (budgeting, saving, debt, investing, tax, insurance, planning, common mistakes) are chunked into ~139 overlapping segments
2. Each chunk is embedded using `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384-dim, multilingual, CPU-only)
3. Embeddings are stored in a local ChromaDB persistent collection
4. When the user asks for advice or queries their finances, the most relevant chunks are retrieved via cosine similarity and injected into the LLM prompt
5. Other intents (logging expenses, greetings) skip retrieval entirely for zero added latency

**Evaluation results (56 test cases):**

| Metric | Score |
|--------|-------|
| Hit Rate | 98.2% |
| Topic Coverage | 85.3% |
| Mean Relevance Score | 0.78 |
| MRR | 0.88 |

```bash
# Re-ingest after editing knowledge files
python -m rag.ingest --force

# Run evaluation
python -m evals.run_eval --verbose

# Run unit tests
python -m pytest tests/test_rag.py -v
```

---

## Safety & Guardrails

FinBot includes a production-grade safety layer that runs on every message with <50ms overhead and zero external API costs:

- **PII Redaction** — credit cards, SSNs, Aadhaar, PAN, bank accounts, phone numbers, emails, and SWIFT/IFSC codes are automatically stripped before reaching the LLM or database. Financial amounts ($500, 450) are preserved.
- **Prompt Injection Defense** — pattern-matched risk scoring blocks instruction overrides, role hijacking, jailbreak attempts, and system prompt extraction. Partial matches are logged but not blocked to avoid false positives.
- **Scope Enforcement** — off-topic queries (poems, jokes, homework, weather) are detected and redirected. Finance keywords in 4 languages plus a permissive default ensure legitimate questions are never blocked.
- **Profanity & Abuse Handling** — severity-based: casual swearing passes through (frustrated users are still legitimate users), only directed hostility or slurs trigger a calm de-escalation redirect. Supports English, Hindi, Tamil, and Spanish.
- **Output Validation**: Pydantic models validate every intent classification from the LLM. Malformed JSON, missing fields, or invalid intents fall back safely to a greeting (no database writes). Response text is stripped of any leaked markdown, and an empty or cut-off reply is replaced with a short retry message.
- **Rate Limiting** — per-session sliding window (15/min, 100/hour) prevents API abuse without external infrastructure.

---

## Offline Fallback

`voice/stt.py` includes a `SpeechToTextLocal` class that runs Whisper locally if internet is unavailable. No GPU required for `small` or `base` model sizes.

---

## License

Developed as an academic project for EAI 6010 at Northeastern University. Open-source under MIT.
