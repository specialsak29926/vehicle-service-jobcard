"""
TTS Service - Text-to-Speech using Microsoft Edge TTS.

Completely FREE - No API key, no billing, no limits!
Supports natural English/Hindi voices.
"""

import asyncio
import structlog
from typing import Optional
from io import BytesIO

import edge_tts

from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


# Map simple language codes to voices
DEFAULT_VOICES = {
    "en": "en-IN-NeerjaNeural",     # Indian English female (default)
    "en-IN": "en-IN-NeerjaNeural",
    "en-US": "en-US-JennyNeural",
    "hi": "hi-IN-SwaraNeural",      # Hindi female
    "hi-IN": "hi-IN-SwaraNeural",
}


class TTSService:
    """
    Text-to-Speech service using Microsoft Edge TTS.

    Features:
    - Completely FREE - no API key needed
    - No usage limits
    - High quality Neural voices
    - Supports Hindi, English (Indian & US accents)
    - Works offline after first use (voices are streamed)
    """

    def __init__(self):
        self.enabled = settings.TTS_ENABLED
        self.default_language = settings.TTS_DEFAULT_LANGUAGE
        self.default_voice = settings.TTS_DEFAULT_VOICE
        self.speaking_rate = settings.TTS_SPEAKING_RATE
        self.pitch = settings.TTS_PITCH

    async def synthesize(
        self,
        text: str,
        language: Optional[str] = None,
        voice: Optional[str] = None,
        speaking_rate: Optional[float] = None,
        pitch: Optional[float] = None,
    ) -> bytes:
        """
        Convert text to speech audio.

        Args:
            text: The text to synthesize
            language: Language code ('hi' for Hindi, 'en' for English)
            voice: Voice name (e.g., 'hi-IN-SwaraNeural')
            speaking_rate: Speech speed modifier (e.g., +10%, -20%)
            pitch: Voice pitch modifier (e.g., +5Hz, -10Hz)

        Returns:
            Audio bytes (MP3 format)

        Raises:
            RuntimeError: If TTS synthesis fails
        """
        if not self.enabled:
            raise RuntimeError("TTS service is disabled")

        # Get voice based on language or use specified voice
        lang = language or self.default_language
        voice_name = voice or self.default_voice or DEFAULT_VOICES.get(lang, "en-IN-NeerjaNeural")

        # Build rate and pitch strings for Edge TTS
        rate = speaking_rate or self.speaking_rate
        voice_pitch = pitch or self.pitch

        # Convert rate (1.0 = normal, 1.2 = +20%, 0.8 = -20%)
        rate_str = f"+{int((rate - 1) * 100)}%" if rate >= 1 else f"{int((rate - 1) * 100)}%"

        # Convert pitch (0 = normal, positive = higher, negative = lower)
        pitch_str = f"+{int(voice_pitch)}Hz" if voice_pitch >= 0 else f"{int(voice_pitch)}Hz"

        logger.info(
            "Synthesizing speech",
            text_length=len(text),
            language=lang,
            voice=voice_name,
            rate=rate_str,
        )

        try:
            # Create Edge TTS communicate object
            communicate = edge_tts.Communicate(
                text=text,
                voice=voice_name,
                rate=rate_str,
                pitch=pitch_str,
            )

            # Collect audio data
            audio_data = BytesIO()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data.write(chunk["data"])

            audio_bytes = audio_data.getvalue()

            logger.info(
                "Speech synthesis complete",
                audio_size=len(audio_bytes),
            )

            return audio_bytes

        except Exception as e:
            logger.error("TTS synthesis error", error=str(e))
            raise RuntimeError(f"TTS synthesis failed: {e}")



# Singleton instance
_tts_service: Optional[TTSService] = None


def get_tts_service() -> TTSService:
    """Get or create the TTS service singleton."""
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service
