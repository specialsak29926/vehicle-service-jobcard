"""
TTS Service - Text-to-Speech using Microsoft Edge TTS.

Completely FREE - No API key, no billing, no limits!
Supports natural English/Hindi voices.
"""

import asyncio
import structlog
from typing import Optional
from enum import Enum
from io import BytesIO

import edge_tts

from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


class TTSVoice(str, Enum):
    """Available TTS voice presets."""
    # Hindi voices
    HINDI_FEMALE_SWARA = "hi-IN-SwaraNeural"      # Female (natural, recommended)
    HINDI_MALE_MADHUR = "hi-IN-MadhurNeural"      # Male (natural)

    # English (Indian accent) voices
    ENGLISH_IN_FEMALE_NEERJA = "en-IN-NeerjaNeural"   # Female Indian English
    ENGLISH_IN_MALE_PRABHAT = "en-IN-PrabhatNeural"   # Male Indian English

    # English (US) voices
    ENGLISH_US_FEMALE_JENNY = "en-US-JennyNeural"     # Female US
    ENGLISH_US_MALE_GUY = "en-US-GuyNeural"           # Male US


class TTSLanguage(str, Enum):
    """Supported TTS languages."""
    HINDI = "hi-IN"
    ENGLISH_IN = "en-IN"
    ENGLISH_US = "en-US"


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

    async def synthesize_with_subtitles(
        self,
        text: str,
        language: Optional[str] = None,
        voice: Optional[str] = None,
    ) -> tuple[bytes, list[dict]]:
        """
        Synthesize speech and get word-level timestamps.

        Returns:
            Tuple of (audio_bytes, subtitles)
            subtitles is a list of {"text": str, "start": float, "end": float}
        """
        lang = language or self.default_language
        voice_name = voice or DEFAULT_VOICES.get(lang, "en-IN-NeerjaNeural")

        try:
            communicate = edge_tts.Communicate(text=text, voice=voice_name)

            audio_data = BytesIO()
            subtitles = []

            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    subtitles.append({
                        "text": chunk["text"],
                        "start": chunk["offset"] / 10000000,  # Convert to seconds
                        "end": (chunk["offset"] + chunk["duration"]) / 10000000,
                    })

            return audio_data.getvalue(), subtitles

        except Exception as e:
            logger.error("TTS synthesis error", error=str(e))
            raise RuntimeError(f"TTS synthesis failed: {e}")

    async def synthesize_to_file(
        self,
        text: str,
        output_path: str,
        language: Optional[str] = None,
        voice: Optional[str] = None,
    ) -> str:
        """
        Synthesize speech and save to file.

        Args:
            text: Text to synthesize
            output_path: Path to save the audio file
            language: Language code
            voice: Voice name

        Returns:
            Path to the saved audio file
        """
        audio_bytes = await self.synthesize(text, language, voice)

        with open(output_path, "wb") as f:
            f.write(audio_bytes)

        return output_path

    def get_available_voices(self) -> list[dict]:
        """Get list of available voice presets for Hindi/English."""
        return [
            # Hindi voices
            {
                "id": TTSVoice.HINDI_FEMALE_SWARA.value,
                "name": "Swara (Hindi Female)",
                "language": "hi-IN",
                "description": "Natural Hindi female voice - best for Hinglish",
            },
            {
                "id": TTSVoice.HINDI_MALE_MADHUR.value,
                "name": "Madhur (Hindi Male)",
                "language": "hi-IN",
                "description": "Natural Hindi male voice",
            },
            # English (Indian) voices
            {
                "id": TTSVoice.ENGLISH_IN_FEMALE_NEERJA.value,
                "name": "Neerja (English-Indian Female)",
                "language": "en-IN",
                "description": "Indian English female voice",
            },
            {
                "id": TTSVoice.ENGLISH_IN_MALE_PRABHAT.value,
                "name": "Prabhat (English-Indian Male)",
                "language": "en-IN",
                "description": "Indian English male voice",
            },
            # English (US) voices
            {
                "id": TTSVoice.ENGLISH_US_FEMALE_JENNY.value,
                "name": "Jenny (English-US Female)",
                "language": "en-US",
                "description": "US English female voice",
            },
            {
                "id": TTSVoice.ENGLISH_US_MALE_GUY.value,
                "name": "Guy (English-US Male)",
                "language": "en-US",
                "description": "US English male voice",
            },
        ]

    @staticmethod
    async def list_all_voices() -> list[dict]:
        """List all available voices from Edge TTS."""
        try:
            voices = await edge_tts.list_voices()
            return [
                {
                    "name": v["Name"],
                    "short_name": v["ShortName"],
                    "language": v["Locale"],
                    "gender": v["Gender"],
                }
                for v in voices
            ]
        except Exception as e:
            logger.error("Failed to list voices", error=str(e))
            return []


# Singleton instance
_tts_service: Optional[TTSService] = None


def get_tts_service() -> TTSService:
    """Get or create the TTS service singleton."""
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service
