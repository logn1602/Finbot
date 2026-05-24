from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings

settings = get_settings()

app = FastAPI(
    title="FinBot API",
    description="AI-powered financial assistant API with expense tracking, budget management, and RAG-powered advice.",
    version=settings.FINBOT_API_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "service": "finbot-api",
        "version": settings.FINBOT_API_VERSION,
    }
