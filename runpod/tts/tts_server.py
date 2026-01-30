"""
XTTS-v2 TTS Server for RunPod

A FastAPI server that wraps Coqui XTTS-v2 model with:
- REST API endpoints
- Input validation
- Language selection
- Optional voice cloning
- Error handling & logging
- GPU/CPU selection
- Temp file cleanup
"""

import os
import uuid
import asyncio
import base64
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager

import torch
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, validator
from TTS.api import TTS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("tts-server")

# Configuration
TEMP_DIR = Path("/tmp/tts_output")
TEMP_DIR.mkdir(exist_ok=True)
MAX_TEXT_LENGTH = 1000  # Maximum characters
CLEANUP_AGE_MINUTES = 30  # Delete files older than this
DEFAULT_SPEAKER_PATH = Path("/workspace/default_speaker.wav")

# Supported languages by XTTS-v2
SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "pl": "Polish",
    "tr": "Turkish",
    "ru": "Russian",
    "nl": "Dutch",
    "cs": "Czech",
    "ar": "Arabic",
    "zh-cn": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "hu": "Hungarian",
}

# Global model instance
tts_model: Optional[TTS] = None
device: str = "cpu"


# Pydantic models for request/response
class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH, description="Text to synthesize")
    language: str = Field(default="hi", description="Language code (hi, en, etc.)")
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Speech speed multiplier")
    speaker_audio_b64: Optional[str] = Field(default=None, description="Base64 encoded speaker reference audio for voice cloning")

    @validator("language")
    def validate_language(cls, v):
        if v not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {v}. Supported: {list(SUPPORTED_LANGUAGES.keys())}")
        return v

    @validator("text")
    def clean_text(cls, v):
        # Basic text normalization
        v = v.strip()
        # Remove excessive whitespace
        v = " ".join(v.split())
        return v


class TTSResponse(BaseModel):
    audio: str = Field(..., description="Base64 encoded WAV audio")
    sample_rate: int = Field(default=24000)
    format: str = Field(default="wav")
    duration_seconds: Optional[float] = None


class TTSFileResponse(BaseModel):
    file_url: str
    file_id: str
    expires_in_seconds: int


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    device: str
    supported_languages: list


def load_model():
    """Load the XTTS-v2 model."""
    global tts_model, device

    if tts_model is not None:
        return tts_model

    logger.info("Loading XTTS-v2 model...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    logger.info(f"Using device: {device}")

    try:
        tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
        logger.info("Model loaded successfully")

        # Create default speaker if not exists
        if not DEFAULT_SPEAKER_PATH.exists():
            logger.info("Creating default speaker reference...")
            tts_model.tts_to_file(
                text="Hello, this is a default speaker voice for the text to speech system.",
                file_path=str(DEFAULT_SPEAKER_PATH),
                language="en"
            )
            logger.info(f"Default speaker saved to {DEFAULT_SPEAKER_PATH}")

    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        raise

    return tts_model


def cleanup_old_files():
    """Remove temporary audio files older than CLEANUP_AGE_MINUTES."""
    try:
        cutoff = datetime.now() - timedelta(minutes=CLEANUP_AGE_MINUTES)
        count = 0
        for file in TEMP_DIR.glob("*.wav"):
            if datetime.fromtimestamp(file.stat().st_mtime) < cutoff:
                file.unlink()
                count += 1
        if count > 0:
            logger.info(f"Cleaned up {count} old audio files")
    except Exception as e:
        logger.error(f"Cleanup error: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("Starting TTS server...")
    load_model()

    # Start periodic cleanup task
    async def periodic_cleanup():
        while True:
            await asyncio.sleep(300)  # Every 5 minutes
            cleanup_old_files()

    cleanup_task = asyncio.create_task(periodic_cleanup())

    yield

    # Shutdown
    cleanup_task.cancel()
    logger.info("TTS server shutting down")


# Create FastAPI app
app = FastAPI(
    title="XTTS-v2 TTS Server",
    description="Text-to-Speech API using Coqui XTTS-v2 with Hindi/English support",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check server health and model status."""
    return HealthResponse(
        status="healthy" if tts_model is not None else "loading",
        model_loaded=tts_model is not None,
        device=device,
        supported_languages=list(SUPPORTED_LANGUAGES.keys())
    )


@app.get("/languages")
async def get_languages():
    """Get list of supported languages."""
    return {"languages": SUPPORTED_LANGUAGES}


@app.post("/tts", response_model=TTSResponse)
async def synthesize_speech(request: TTSRequest, background_tasks: BackgroundTasks):
    """
    Synthesize speech from text.

    Returns base64 encoded audio.
    """
    if tts_model is None:
        raise HTTPException(status_code=503, detail="Model not loaded yet")

    try:
        logger.info(f"TTS request: text={request.text[:50]}..., lang={request.language}")

        # Generate unique output path
        output_id = str(uuid.uuid4())
        output_path = TEMP_DIR / f"{output_id}.wav"

        # Handle speaker reference for voice cloning
        speaker_wav = str(DEFAULT_SPEAKER_PATH)
        temp_speaker_path = None

        if request.speaker_audio_b64:
            try:
                speaker_bytes = base64.b64decode(request.speaker_audio_b64)
                temp_speaker_path = TEMP_DIR / f"speaker_{output_id}.wav"
                temp_speaker_path.write_bytes(speaker_bytes)
                speaker_wav = str(temp_speaker_path)
                logger.info("Using custom speaker reference")
            except Exception as e:
                logger.warning(f"Failed to decode speaker audio: {e}, using default")

        # Generate speech
        tts_model.tts_to_file(
            text=request.text,
            file_path=str(output_path),
            speaker_wav=speaker_wav,
            language=request.language,
            speed=request.speed
        )

        # Read and encode audio
        audio_bytes = output_path.read_bytes()
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

        # Calculate approximate duration (WAV header + samples)
        # WAV at 24kHz, 16-bit mono: duration = (file_size - 44) / (24000 * 2)
        duration = (len(audio_bytes) - 44) / (24000 * 2)

        # Schedule cleanup
        background_tasks.add_task(lambda: output_path.unlink(missing_ok=True))
        if temp_speaker_path:
            background_tasks.add_task(lambda: temp_speaker_path.unlink(missing_ok=True))

        logger.info(f"Generated {duration:.2f}s audio for request")

        return TTSResponse(
            audio=audio_b64,
            sample_rate=24000,
            format="wav",
            duration_seconds=round(duration, 2)
        )

    except Exception as e:
        logger.error(f"TTS error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tts/file", response_model=TTSFileResponse)
async def synthesize_to_file(request: TTSRequest):
    """
    Synthesize speech and return a file URL.

    Use this for larger texts or when you need to download the file.
    """
    if tts_model is None:
        raise HTTPException(status_code=503, detail="Model not loaded yet")

    try:
        output_id = str(uuid.uuid4())
        output_path = TEMP_DIR / f"{output_id}.wav"

        speaker_wav = str(DEFAULT_SPEAKER_PATH)

        tts_model.tts_to_file(
            text=request.text,
            file_path=str(output_path),
            speaker_wav=speaker_wav,
            language=request.language,
            speed=request.speed
        )

        return TTSFileResponse(
            file_url=f"/tts/download/{output_id}",
            file_id=output_id,
            expires_in_seconds=CLEANUP_AGE_MINUTES * 60
        )

    except Exception as e:
        logger.error(f"TTS file error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tts/download/{file_id}")
async def download_audio(file_id: str):
    """Download a generated audio file."""
    file_path = TEMP_DIR / f"{file_id}.wav"

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found or expired")

    return FileResponse(
        path=str(file_path),
        media_type="audio/wav",
        filename=f"tts_{file_id}.wav"
    )


# For running directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
