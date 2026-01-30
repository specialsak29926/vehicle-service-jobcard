"""
STT Factory for selecting between OpenAI Whisper API and local Whisper.

Usage:
    from app.services.stt_factory import get_stt_service

    stt_service = get_stt_service(audio_service)
    result = stt_service.transcribe_from_path(audio_path, job_card_id)
"""

from typing import Optional, Protocol, TYPE_CHECKING
from uuid import UUID

from app.config import get_settings

if TYPE_CHECKING:
    from app.services.audio_service import AudioService


class STTServiceProtocol(Protocol):
    """Protocol defining the interface for STT services."""

    def transcribe_from_path(
        self,
        audio_path: str,
        job_card_id: Optional[UUID] = None,
    ) -> dict:
        """Transcribe audio from storage path."""
        ...

    def transcribe_from_bytes(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        job_card_id: Optional[UUID] = None,
    ) -> dict:
        """Transcribe audio from bytes."""
        ...

    def transcribe_with_timestamps(
        self,
        audio_path: str,
        job_card_id: Optional[UUID] = None,
    ) -> dict:
        """Transcribe audio with timestamps."""
        ...


def get_stt_service(audio_service: Optional["AudioService"] = None) -> STTServiceProtocol:
    """
    Get the appropriate STT service based on configuration.

    Args:
        audio_service: Optional AudioService instance for MinIO access

    Returns:
        STT service instance (OpenAI or local Whisper)

    Configuration:
        Set STT_PROVIDER environment variable:
        - "openai": Use OpenAI Whisper API (requires OPENAI_API_KEY)
        - "local" (default): Use local faster-whisper
    """
    settings = get_settings()
    provider = settings.STT_PROVIDER.lower()

    if provider == "openai":
        from app.services.stt_service import STTService
        return STTService(audio_service)
    else:
        # Default to local Whisper
        from app.services.local_stt_service import LocalSTTService
        return LocalSTTService(audio_service)


def get_stt_provider_name() -> str:
    """Get the current STT provider name for display/logging."""
    settings = get_settings()
    provider = settings.STT_PROVIDER.lower()

    if provider == "openai":
        return f"OpenAI Whisper ({settings.WHISPER_MODEL})"
    else:
        return f"Local Whisper ({settings.LOCAL_WHISPER_MODEL})"
