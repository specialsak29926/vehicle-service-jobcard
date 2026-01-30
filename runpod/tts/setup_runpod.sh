#!/bin/bash
# ===========================================
# XTTS-v2 TTS Server Setup for RunPod
# ===========================================
# Copy and paste this entire script into RunPod Web Terminal

echo "=========================================="
echo "Setting up XTTS-v2 TTS Server..."
echo "=========================================="

# 1. Install dependencies
echo "[1/4] Installing Python packages..."
pip install -q TTS fastapi uvicorn python-multipart

# 2. Create directories
echo "[2/4] Creating directories..."
mkdir -p /workspace/tts
mkdir -p /tmp/tts_output

# 3. Create the server file
echo "[3/4] Creating TTS server..."
cat > /workspace/tts/server.py << 'SERVEREOF'
"""XTTS-v2 TTS Server"""
import os, uuid, base64, logging
from pathlib import Path
from typing import Optional
import torch
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field, validator
from TTS.api import TTS

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("tts")

TEMP_DIR = Path("/tmp/tts_output")
TEMP_DIR.mkdir(exist_ok=True)
DEFAULT_SPEAKER = Path("/workspace/default_speaker.wav")
SUPPORTED_LANGS = ["en", "hi", "es", "fr", "de", "it", "pt", "pl", "tr", "ru", "nl", "cs", "ar", "zh-cn", "ja", "ko"]

# Global model
tts_model = None
device = "cpu"

class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    language: str = Field(default="hi")
    speed: float = Field(default=1.0, ge=0.5, le=2.0)

    @validator("language")
    def check_lang(cls, v):
        if v not in SUPPORTED_LANGS:
            raise ValueError(f"Unsupported: {v}")
        return v

class TTSResponse(BaseModel):
    audio: str
    sample_rate: int = 24000
    format: str = "wav"

app = FastAPI(title="XTTS-v2 TTS Server")

@app.on_event("startup")
async def startup():
    global tts_model, device
    logger.info("Loading XTTS-v2 model...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    logger.info(f"Model loaded on {device}")

    if not DEFAULT_SPEAKER.exists():
        logger.info("Creating default speaker...")
        tts_model.tts_to_file(
            text="Hello, this is the default voice for text to speech.",
            file_path=str(DEFAULT_SPEAKER),
            language="en"
        )

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": tts_model is not None, "device": device}

@app.get("/languages")
def languages():
    return {"languages": SUPPORTED_LANGS}

@app.post("/tts", response_model=TTSResponse)
def synthesize(request: TTSRequest, background_tasks: BackgroundTasks):
    if tts_model is None:
        raise HTTPException(503, "Model not loaded")

    try:
        output_id = str(uuid.uuid4())
        output_path = TEMP_DIR / f"{output_id}.wav"

        logger.info(f"Generating: {request.text[:50]}... (lang={request.language})")

        tts_model.tts_to_file(
            text=request.text,
            file_path=str(output_path),
            speaker_wav=str(DEFAULT_SPEAKER),
            language=request.language,
            speed=request.speed
        )

        audio_bytes = output_path.read_bytes()
        audio_b64 = base64.b64encode(audio_bytes).decode()

        background_tasks.add_task(lambda p=output_path: p.unlink(missing_ok=True))

        return TTSResponse(audio=audio_b64)

    except Exception as e:
        logger.error(f"Error: {e}")
        raise HTTPException(500, str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
SERVEREOF

# 4. Run the server
echo "[4/4] Starting TTS server on port 8000..."
echo ""
echo "=========================================="
echo "Server starting! First load takes 1-2 minutes."
echo ""
echo "Your TTS endpoint will be:"
echo "https://YOUR_POD_ID-8000.proxy.runpod.net/tts"
echo ""
echo "Test with:"
echo 'curl -X POST "https://YOUR_POD_ID-8000.proxy.runpod.net/tts" \'
echo '  -H "Content-Type: application/json" \'
echo '  -d '\''{"text": "Namaste! Aap kaise hain?", "language": "hi"}'\'''
echo "=========================================="
echo ""

cd /workspace/tts
python server.py
