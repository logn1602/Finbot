from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings
from api.dependencies import get_current_user
from api.middleware.logging import RequestLoggingMiddleware
from api.routes import chat, dashboard, expenses, budgets, metrics, voice

settings = get_settings()

app = FastAPI(
    title="FinBot API",
    description="AI-powered financial assistant API with expense tracking, budget management, and RAG-powered advice.",
    version=settings.FINBOT_API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(expenses.router)
app.include_router(budgets.router)
app.include_router(voice.router)
app.include_router(dashboard.router)
app.include_router(metrics.router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "service": "finbot-api",
        "version": settings.FINBOT_API_VERSION,
    }


@app.get("/api/v1/me", tags=["Auth"])
async def get_me(user: dict = Depends(get_current_user)):
    return {"user_id": user["id"], "email": user["email"]}
