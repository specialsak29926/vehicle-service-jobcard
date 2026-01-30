"""
Speech-to-Text Service using OpenAI Whisper API.

Handles audio transcription for Hinglish (Hindi-English) audio recordings.
Keeps the original Hinglish text as-is without translation.
"""

import io
import tempfile
import os
from pathlib import Path
from typing import Optional
from uuid import UUID

import structlog
from openai import OpenAI

from app.config import get_settings
from app.services.audio_service import AudioService

logger = structlog.get_logger()


class STTService:
    """Speech-to-Text service using OpenAI Whisper."""

    def __init__(self, audio_service: Optional[AudioService] = None):
        self.settings = get_settings()
        self.audio_service = audio_service or AudioService()

        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.settings.OPENAI_API_KEY)

        # Whisper model to use
        self.model = self.settings.WHISPER_MODEL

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
            "Starting transcription",
            audio_path=audio_path,
            job_card_id=str(job_card_id) if job_card_id else None,
        )

        try:
            # Download audio from MinIO to temp file
            audio_data = self._download_audio(audio_path)

            # Transcribe using Whisper
            result = self._transcribe_audio(audio_data, audio_path)

            logger.info(
                "Transcription complete",
                job_card_id=str(job_card_id) if job_card_id else None,
                transcript_length=len(result.get("transcript", "")),
                detected_language=result.get("language"),
            )

            return result

        except Exception as e:
            logger.error(
                "Transcription failed",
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
            "Starting transcription from bytes",
            filename=filename,
            size_bytes=len(audio_bytes),
            job_card_id=str(job_card_id) if job_card_id else None,
        )

        try:
            result = self._transcribe_audio(audio_bytes, filename)

            logger.info(
                "Transcription complete",
                job_card_id=str(job_card_id) if job_card_id else None,
                transcript_length=len(result.get("transcript", "")),
            )

            return result

        except Exception as e:
            logger.error(
                "Transcription failed",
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
        Call OpenAI Whisper API for transcription.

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

        # Create a temporary file (Whisper API needs a file-like object with name)
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_file:
            tmp_file.write(audio_data)
            tmp_file_path = tmp_file.name

        try:
            # Open the temp file for reading
            with open(tmp_file_path, "rb") as audio_file:
                # Call Whisper API
                # Note: We don't specify language to let Whisper auto-detect
                # This works better for Hinglish (code-mixed) audio
                response = self.client.audio.transcriptions.create(
                    model=self.model,
                    file=audio_file,
                    response_format="verbose_json",  # Get timestamps and language info
                    # Don't set language - let Whisper auto-detect for Hinglish
                )

            # Extract results
            transcript = response.text
            language = getattr(response, "language", "hi")  # Default to Hindi
            duration = getattr(response, "duration", None)

            # Get word-level timestamps if available
            segments = []
            if hasattr(response, "segments"):
                for segment in response.segments:
                    segments.append({
                        "start": segment.get("start", 0),
                        "end": segment.get("end", 0),
                        "text": segment.get("text", ""),
                    })

            return {
                "transcript": transcript,
                "language": language,
                "duration": duration,
                "segments": segments,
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

        Useful for mapping issues back to specific parts of the audio.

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


class STTServiceError(Exception):
    """Exception raised for STT service errors."""
    pass


# Singleton instance
_stt_service: Optional[STTService] = None


def get_stt_service() -> STTService:
    """Get or create the STT service singleton."""
    global _stt_service
    if _stt_service is None:
        _stt_service = STTService()
    return _stt_service
