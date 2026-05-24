from typing import Optional

from pydantic import BaseModel, Field

from api.schemas.chat import IntentDetail


class STTResponse(BaseModel):
    """Result of speech-to-text transcription."""
    text: str
    detected_language: str
    latency_ms: float


class TTSRequest(BaseModel):
    """Payload for text-to-speech synthesis."""
    text: str = Field(..., min_length=1, max_length=5000)
    language: str = "en"


class TTSResponse(BaseModel):
    """Result of text-to-speech synthesis."""
    audio_base64: str
    voice_used: str
    latency_ms: float


class ConverseRequest(BaseModel):
    """Optional metadata for the voice converse endpoint."""
    language: Optional[str] = None


class ConverseResponse(BaseModel):
    """Full voice-in → voice-out pipeline result."""
    text_response: str
    audio_base64: str
    intent: IntentDetail
    detected_language: str
    latency_ms: float
