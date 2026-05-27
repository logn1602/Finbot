from typing import Optional

from pydantic import BaseModel, Field

from api.schemas.chat import IntentDetail


class STTResponse(BaseModel):
    """Result of speech-to-text transcription."""

    text: str = Field(description="Transcribed text")
    detected_language: str = Field(description="ISO language code detected from audio")
    latency_ms: float = Field(description="Transcription time (ms)")


class TTSRequest(BaseModel):
    """Payload for text-to-speech synthesis."""

    text: str = Field(..., min_length=1, max_length=5000, description="Text to synthesize into speech")
    language: str = Field(default="en", description="ISO language code for voice selection")

    model_config = {
        "json_schema_extra": {
            "examples": [{"text": "Your spending looks good this month!", "language": "en"}],
        },
    }


class TTSResponse(BaseModel):
    """Result of text-to-speech synthesis."""

    audio_base64: str = Field(description="Base64-encoded MP3 audio")
    voice_used: str = Field(description="Edge-TTS voice name used (e.g. en-US-GuyNeural)")
    latency_ms: float = Field(description="Synthesis time (ms)")


class ConverseRequest(BaseModel):
    """Optional metadata for the voice converse endpoint."""

    language: Optional[str] = Field(default=None, description="Language hint — auto-detected from audio if omitted")


class ConverseResponse(BaseModel):
    """Full voice-in / voice-out pipeline result."""

    user_text: str = Field(description="User's transcribed speech")
    text_response: str = Field(description="Assistant's text response")
    audio_base64: str = Field(description="Base64-encoded MP3 of the spoken response")
    intent: IntentDetail
    detected_language: str = Field(description="Language detected from the audio input")
    latency_ms: float = Field(description="Total pipeline time: STT + chat + TTS (ms)")
