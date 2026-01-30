"""
Local Speech-to-Text Service using faster-whisper.

Uses locally running Whisper model for audio transcription.
Handles Hinglish (Hindi-English) audio without requiring OpenAI API.
"""

import os
import tempfile
from pathlib import Path
from typing import Optional
from uuid import UUID

import structlog

from app.config import get_settings
from app.services.audio_service import AudioService

logger = structlog.get_logger()

# Lazy load faster-whisper to avoid import errors if not installed
_whisper_model = None


def get_whisper_model():
    """Get or create the Whisper model singleton."""
    global _whisper_model

    if _whisper_model is None:
        from faster_whisper import WhisperModel

        settings = get_settings()
        model_size = settings.LOCAL_WHISPER_MODEL
        device = settings.LOCAL_WHISPER_DEVICE
        compute_type = settings.LOCAL_WHISPER_COMPUTE_TYPE

        # Auto-detect device
        if device == "auto":
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
            # CPU doesn't support float16
            if device == "cpu" and compute_type == "float16":
                compute_type = "int8"

        logger.info(
            "Loading local Whisper model",
            model=model_size,
            device=device,
            compute_type=compute_type,
        )

        _whisper_model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
        )

        logger.info("Whisper model loaded successfully")

    return _whisper_model


class LocalSTTService:
    """Speech-to-Text service using local faster-whisper."""

    def __init__(self, audio_service: Optional[AudioService] = None):
        self.settings = get_settings()
        self.audio_service = audio_service or AudioService()

    def transcribe_from_path(
        self,
        audio_path: str,
        job_card_id: Optional[UUID] = None,
    ) -> dict:
        """
        Transcribe audio from MinIO storage path.

        Args:
            audio_path: MinIO path to the audio file
            job_card_id: Optional job card ID for logging

        Returns:
            Dict with 'transcript', 'language', 'duration' keys
        """
        logger.info(
            "Starting local transcription",
            audio_path=audio_path,
            job_card_id=str(job_card_id) if job_card_id else None,
        )

        try:
            # Download audio from MinIO to temp file
            audio_data = self._download_audio(audio_path)

            # Transcribe using local Whisper
            result = self._transcribe_audio(audio_data, audio_path)

            logger.info(
                "Local transcription complete",
                job_card_id=str(job_card_id) if job_card_id else None,
                transcript_length=len(result.get("transcript", "")),
                detected_language=result.get("language"),
            )

            return result

        except Exception as e:
            logger.error(
                "Local transcription failed",
                audio_path=audio_path,
                job_card_id=str(job_card_id) if job_card_id else None,
                error=str(e),
            )
            raise

    def transcribe_from_bytes(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        job_card_id: Optional[UUID] = None,
    ) -> dict:
        """
        Transcribe audio from bytes.

        Args:
            audio_bytes: Raw audio bytes
            filename: Filename with extension for format detection
            job_card_id: Optional job card ID for logging

        Returns:
            Dict with 'transcript', 'language', 'duration' keys
        """
        logger.info(
            "Starting local transcription from bytes",
            filename=filename,
            size_bytes=len(audio_bytes),
            job_card_id=str(job_card_id) if job_card_id else None,
        )

        try:
            result = self._transcribe_audio(audio_bytes, filename)

            logger.info(
                "Local transcription complete",
                job_card_id=str(job_card_id) if job_card_id else None,
                transcript_length=len(result.get("transcript", "")),
            )

            return result

        except Exception as e:
            logger.error(
                "Local transcription failed",
                filename=filename,
                job_card_id=str(job_card_id) if job_card_id else None,
                error=str(e),
            )
            raise

    def _download_audio(self, audio_path: str) -> bytes:
        """Download audio file from MinIO."""
        try:
            response = self.audio_service.client.get_object(
                self.audio_service.bucket,
                audio_path,
            )
            audio_data = response.read()
            response.close()
            response.release_conn()
            return audio_data
        except Exception as e:
            logger.error("Failed to download audio from MinIO", path=audio_path, error=str(e))
            raise

    def _transcribe_audio(self, audio_data: bytes, filename: str) -> dict:
        """
        Transcribe audio using local faster-whisper.

        Args:
            audio_data: Raw audio bytes
            filename: Filename for format detection

        Returns:
            Dict with transcript and metadata
        """
        # Get file extension
        ext = Path(filename).suffix.lower()
        if not ext:
            ext = ".wav"

        # Create a temporary file
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_file:
            tmp_file.write(audio_data)
            tmp_file_path = tmp_file.name

        try:
            # Get the model
            model = get_whisper_model()

            # Transcribe
            # Don't specify language to let Whisper auto-detect (better for Hinglish)
            segments, info = model.transcribe(
                tmp_file_path,
                beam_size=5,
                vad_filter=True,  # Filter out silence
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                ),
            )

            # Collect segments
            transcript_parts = []
            segment_list = []

            for segment in segments:
                transcript_parts.append(segment.text)
                segment_list.append({
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text.strip(),
                })

            transcript = " ".join(transcript_parts).strip()

            return {
                "transcript": transcript,
                "language": info.language,
                "duration": info.duration,
                "segments": segment_list,
                "language_probability": info.language_probability,
            }

        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_file_path)
            except Exception:
                pass

    def transcribe_with_timestamps(
        self,
        audio_path: str,
        job_card_id: Optional[UUID] = None,
    ) -> dict:
        """
        Transcribe audio with word-level timestamps.

        Args:
            audio_path: MinIO path to the audio file
            job_card_id: Optional job card ID for logging

        Returns:
            Dict with 'transcript', 'segments' (with timestamps), 'language'
        """
        return self.transcribe_from_path(audio_path, job_card_id)

    async def transcribe(self, audio_bytes: bytes, filename: str = "audio.wav") -> Optional[str]:
        """
        Async transcribe method for conversation service.

        Args:
            audio_bytes: Raw audio bytes
            filename: Filename for format detection

        Returns:
            Transcribed text or None if failed
        """
        try:
            result = self.transcribe_from_bytes(audio_bytes, filename)
            return result.get("transcript")
        except Exception as e:
            logger.error("Async transcription failed", error=str(e))
            return None


class LocalSTTServiceError(Exception):
    """Exception raised for local STT service errors."""
    pass
