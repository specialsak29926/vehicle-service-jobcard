from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_NAME: str = "Vehicle Service JobCard API"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://jobcard:jobcard123@localhost:5432/jobcard_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin123"
    MINIO_BUCKET: str = "audio-files"
    MINIO_MEDIA_BUCKET: str = "media-files"  # For images and videos
    MINIO_SECURE: bool = False

    # Session Authentication
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    SESSION_EXPIRE_HOURS: int = 24 * 7  # 7 days
    SESSION_REFRESH_ON_ACTIVITY: bool = True  # Extend session on each request
    SESSION_MAX_PER_USER: int = 5  # Max concurrent sessions per user

    # SMS (MSG91)
    MSG91_AUTH_KEY: Optional[str] = None
    MSG91_TEMPLATE_ID: Optional[str] = None

    # Speech-to-Text Provider
    STT_PROVIDER: str = "local"  # "openai" or "local" (faster-whisper)

    # OpenAI Whisper (if STT_PROVIDER=openai)
    OPENAI_API_KEY: str = ""
    WHISPER_MODEL: str = "whisper-1"  # OpenAI Whisper model

    # Local Whisper (if STT_PROVIDER=local) - uses faster-whisper
    LOCAL_WHISPER_MODEL: str = "medium"  # tiny, base, small, medium, large-v3
    LOCAL_WHISPER_DEVICE: str = "auto"  # "auto", "cuda", "cpu"
    LOCAL_WHISPER_COMPUTE_TYPE: str = "float16"  # float16, int8, float32

    # Audio Preprocessing
    AUDIO_TARGET_SAMPLE_RATE: int = 16000
    AUDIO_NOISE_REDUCTION_ENABLED: bool = True
    AUDIO_VAD_ENABLED: bool = True
    AUDIO_VAD_AGGRESSIVENESS: int = 2  # 0-3, higher = more aggressive

    # RunPod (Hinglish to English Translation)
    RUNPOD_API_KEY: str = ""
    RUNPOD_ENDPOINT_URL: str = ""  # e.g., https://api.runpod.ai/v2/{endpoint_id}/runsync
    TRANSLATION_MODEL_TYPE: str = "llm"  # "llm" | "indictrans2" | "nllb"
    TRANSLATION_MODEL_NAME: str = "mistralai/Mistral-7B-Instruct-v0.2"  # For vLLM
    TRANSLATION_ENABLED: bool = True  # Set False to skip translation

    # LLM Provider Selection
    LLM_PROVIDER: str = "runpod"  # "claude" or "runpod" (Qwen 2.5)

    # Claude API (LLM) - Problem Extraction & Diagnosis
    CLAUDE_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    CLAUDE_MAX_RETRIES: int = 3
    CLAUDE_TIMEOUT_SECONDS: int = 60

    # RunPod LLM (Qwen 2.5) - Open Source Alternative
    # Qwen 2.5 supports 1M+ input context, but generation is limited to 8192 tokens
    RUNPOD_LLM_ENDPOINT_URL: str = ""  # RunPod serverless or vLLM endpoint
    RUNPOD_LLM_MODEL_NAME: str = "Qwen/Qwen2.5-14B-Instruct"  # 7B/14B/32B
    RUNPOD_LLM_MAX_TOKENS: int = 4096  # Max generation tokens (model limit: 8192)
    RUNPOD_LLM_TEMPERATURE: float = 0.1
    RUNPOD_LLM_TIMEOUT_SECONDS: int = 120

    # VLM (Vision Language Model) - Qwen-VL for image analysis
    VLM_ENABLED: bool = True  # Enable/disable VLM processing
    RUNPOD_VLM_ENDPOINT_URL: str = ""  # RunPod Qwen-VL endpoint
    RUNPOD_VLM_API_KEY: str = ""  # Can be same as RUNPOD_API_KEY or separate
    RUNPOD_VLM_MODEL_NAME: str = "Qwen/Qwen3-VL-8B-Instruct"
    VLM_MAX_TOKENS: int = 2048
    VLM_TEMPERATURE: float = 0.1
    VLM_TIMEOUT_SECONDS: int = 180  # Longer timeout for image processing

    # TTS (Text-to-Speech) - Microsoft Edge TTS (FREE!)
    # No API key needed, no usage limits, high quality neural voices
    TTS_ENABLED: bool = True
    TTS_DEFAULT_VOICE: str = "en-IN-NeerjaNeural"  # English-Indian female voice
    TTS_DEFAULT_LANGUAGE: str = "en"  # "en" for English, "hi" for Hindi
    TTS_SPEAKING_RATE: float = 1.0  # 0.5 to 2.0 (1.0 = normal)
    TTS_PITCH: float = 0.0  # -50 to +50 Hz

    # Conversation Settings
    CONVERSATION_SESSION_TIMEOUT_MINUTES: int = 30  # Auto-expire inactive sessions
    CONVERSATION_MAX_AUDIO_DURATION_SECONDS: int = 60  # Max per response

    # Gemini Image Generation (for guided repair step illustrations)
    GEMINI_API_KEY: str = ""
    GEMINI_IMAGE_MODEL: str = "gemini-2.0-flash-exp"  # Free tier: 500 images/day
    GEMINI_IMAGE_TIMEOUT_SECONDS: int = 30

    # Diagnosis Settings
    DEFAULT_LABOR_RATE_INR: float = 500.0
    DIAGNOSIS_AUTO_RUN: bool = True  # Auto-run diagnosis after extraction

    # Service Center Info (for job card print)
    SERVICE_CENTER_NAME: str = "Auto Service Center"
    SERVICE_CENTER_ADDRESS: str = "123 Main Road, City"
    SERVICE_CENTER_PHONE: str = "+91-9999999999"
    SERVICE_CENTER_EMAIL: Optional[str] = None
    SERVICE_CENTER_GSTIN: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra env vars not defined in Settings


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
