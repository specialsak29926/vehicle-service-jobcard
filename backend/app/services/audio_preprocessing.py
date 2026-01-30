"""
Audio Preprocessing Service for Vehicle Service JobCard System.

Processes Hinglish audio recordings with:
- Format conversion (any format -> WAV)
- Noise reduction (spectral gating for garage/engine noise)
- Audio normalization (volume + sample rate)
- Voice Activity Detection (remove silence)
"""

import io
import uuid
import struct
from dataclasses import dataclass
from typing import Optional, TYPE_CHECKING

import numpy as np
import librosa
import noisereduce as nr
import soundfile as sf
import webrtcvad
from pydub import AudioSegment
import structlog

from app.core.audio_config import AudioPreprocessingConfig

if TYPE_CHECKING:
    from app.services.audio_service import AudioService

logger = structlog.get_logger()


@dataclass
class PreprocessingResult:
    """Result of audio preprocessing."""

    processed_audio_path: str
    original_duration_seconds: float
    processed_duration_seconds: float
    speech_regions_count: int
    noise_reduction_applied: bool
    original_format: str
    metadata: dict


class FormatConverter:
    """Handles audio format conversion to WAV."""

    SUPPORTED_FORMATS = {
        "audio/wav": "wav",
        "audio/wave": "wav",
        "audio/x-wav": "wav",
        "audio/mpeg": "mp3",
        "audio/mp3": "mp3",
        "audio/mp4": "m4a",
        "audio/m4a": "m4a",
        "audio/x-m4a": "m4a",
        "audio/aac": "aac",
        "audio/aacp": "aac",
        "audio/3gpp": "3gp",
        "audio/3gpp2": "3g2",
        "audio/amr": "amr",
        "audio/webm": "webm",
        "audio/ogg": "ogg",
        "video/mp4": "mp4",  # Sometimes m4a files are sent as video/mp4
        "application/octet-stream": None,  # Will detect from file
    }

    def convert_to_wav(
        self,
        audio_bytes: bytes,
        source_format: str,
    ) -> tuple[np.ndarray, int]:
        """
        Convert audio bytes to numpy array and sample rate.

        Args:
            audio_bytes: Raw audio file bytes
            source_format: MIME type of the source audio

        Returns:
            Tuple of (audio_array as float32, sample_rate)
        """
        format_key = self.SUPPORTED_FORMATS.get(source_format)

        # Use pydub to decode any format (requires ffmpeg)
        # If format_key is None, let pydub/ffmpeg auto-detect the format
        if format_key:
            audio_segment = AudioSegment.from_file(
                io.BytesIO(audio_bytes),
                format=format_key,
            )
        else:
            # Auto-detect format - pydub will use ffmpeg's format detection
            logger.info(
                "Unknown content type, letting ffmpeg auto-detect format",
                content_type=source_format,
            )
            audio_segment = AudioSegment.from_file(io.BytesIO(audio_bytes))

        # Convert to mono if stereo
        if audio_segment.channels > 1:
            audio_segment = audio_segment.set_channels(1)

        # Get raw samples as numpy array
        samples = np.array(audio_segment.get_array_of_samples())

        # Normalize to float32 [-1, 1]
        samples = samples.astype(np.float32) / 32768.0

        return samples, audio_segment.frame_rate


class NoiseReducer:
    """Removes background noise using spectral gating."""

    def __init__(self, config: AudioPreprocessingConfig):
        self.config = config

    def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """
        Apply noise reduction optimized for garage/engine noise.

        Uses spectral gating which works well for stationary noise
        like running engines, machinery, and HVAC systems.

        Args:
            audio: Audio signal as numpy array
            sample_rate: Sample rate in Hz

        Returns:
            Noise-reduced audio signal
        """
        if not self.config.noise_reduction_enabled:
            return audio

        # Apply noisereduce with stationary noise assumption
        # This is ideal for consistent background noise like engines
        reduced = nr.reduce_noise(
            y=audio,
            sr=sample_rate,
            stationary=self.config.noise_reduction_stationary,
            prop_decrease=self.config.noise_reduction_strength,
            n_fft=2048,  # Good balance for speech
            hop_length=512,
        )

        return reduced


class AudioNormalizer:
    """Normalizes audio volume and sample rate."""

    def __init__(self, config: AudioPreprocessingConfig):
        self.config = config

    def normalize(
        self,
        audio: np.ndarray,
        current_sr: int,
    ) -> tuple[np.ndarray, int]:
        """
        Normalize volume and resample to target rate.

        Args:
            audio: Audio signal as numpy array
            current_sr: Current sample rate

        Returns:
            Tuple of (normalized_audio, new_sample_rate)
        """
        # Resample if needed
        if current_sr != self.config.target_sample_rate:
            audio = librosa.resample(
                audio,
                orig_sr=current_sr,
                target_sr=self.config.target_sample_rate,
            )

        # Normalize volume to target dB
        current_rms = np.sqrt(np.mean(audio**2))
        if current_rms > 0:
            target_rms = 10 ** (self.config.target_db / 20)
            audio = audio * (target_rms / current_rms)

        # Clip to prevent clipping distortion
        audio = np.clip(audio, -1.0, 1.0)

        return audio, self.config.target_sample_rate


class VADProcessor:
    """Voice Activity Detection for silence removal."""

    def __init__(self, config: AudioPreprocessingConfig):
        self.config = config
        self.vad = webrtcvad.Vad(config.vad_aggressiveness)

    def detect_speech_regions(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> list[tuple[float, float]]:
        """
        Detect speech regions in audio.

        Args:
            audio: Audio signal as numpy array
            sample_rate: Sample rate in Hz

        Returns:
            List of (start_seconds, end_seconds) tuples for speech segments
        """
        if not self.config.vad_enabled:
            return [(0, len(audio) / sample_rate)]

        # webrtcvad requires specific sample rates
        if sample_rate not in [8000, 16000, 32000, 48000]:
            audio = librosa.resample(audio, orig_sr=sample_rate, target_sr=16000)
            sample_rate = 16000

        # Convert to 16-bit PCM
        audio_int16 = (audio * 32767).astype(np.int16)

        # Frame size must be 10, 20, or 30 ms
        frame_duration_ms = 30
        frame_size = int(sample_rate * frame_duration_ms / 1000)

        speech_regions = []
        is_speech = False
        speech_start = 0.0

        for i in range(0, len(audio_int16) - frame_size, frame_size):
            frame = audio_int16[i : i + frame_size]
            frame_bytes = struct.pack(f"{len(frame)}h", *frame)

            try:
                frame_is_speech = self.vad.is_speech(frame_bytes, sample_rate)
            except Exception:
                frame_is_speech = True  # Assume speech on error

            timestamp = i / sample_rate

            if frame_is_speech and not is_speech:
                speech_start = timestamp
                is_speech = True
            elif not frame_is_speech and is_speech:
                speech_regions.append((speech_start, timestamp))
                is_speech = False

        # Handle case where audio ends during speech
        if is_speech:
            speech_regions.append((speech_start, len(audio) / sample_rate))

        # Merge nearby regions and filter short ones
        merged = self._merge_regions(speech_regions)

        return merged

    def _merge_regions(
        self,
        regions: list[tuple[float, float]],
    ) -> list[tuple[float, float]]:
        """Merge nearby speech regions and filter short ones."""
        if not regions:
            return []

        min_duration = self.config.min_speech_duration_ms / 1000
        padding = self.config.padding_ms / 1000

        merged = []
        current_start, current_end = regions[0]

        for start, end in regions[1:]:
            # If gap is small, merge regions
            if start - current_end < 0.5:  # 500ms gap threshold
                current_end = end
            else:
                if current_end - current_start >= min_duration:
                    merged.append(
                        (
                            max(0, current_start - padding),
                            current_end + padding,
                        )
                    )
                current_start, current_end = start, end

        # Don't forget last region
        if current_end - current_start >= min_duration:
            merged.append(
                (
                    max(0, current_start - padding),
                    current_end + padding,
                )
            )

        return merged

    def remove_silence(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """
        Remove non-speech segments from audio.

        Args:
            audio: Audio signal as numpy array
            sample_rate: Sample rate in Hz

        Returns:
            Audio with silence removed
        """
        regions = self.detect_speech_regions(audio, sample_rate)

        if not regions:
            # No speech detected, return original
            return audio

        # Extract speech segments
        segments = []
        for start, end in regions:
            start_sample = int(start * sample_rate)
            end_sample = int(end * sample_rate)
            segments.append(audio[start_sample:end_sample])

        # Concatenate with small silence between segments
        silence = np.zeros(int(0.1 * sample_rate))  # 100ms silence
        result = []
        for i, segment in enumerate(segments):
            result.append(segment)
            if i < len(segments) - 1:
                result.append(silence)

        return np.concatenate(result) if result else audio


class AudioPreprocessingService:
    """Main orchestrator for audio preprocessing pipeline."""

    def __init__(
        self,
        audio_service: "AudioService",
        config: Optional[AudioPreprocessingConfig] = None,
    ):
        self.audio_service = audio_service
        self.config = config or AudioPreprocessingConfig()

        self.format_converter = FormatConverter()
        self.noise_reducer = NoiseReducer(self.config)
        self.normalizer = AudioNormalizer(self.config)
        self.vad_processor = VADProcessor(self.config)

    def preprocess(
        self,
        original_path: str,
        tenant_id: uuid.UUID,
        content_type: str,
    ) -> PreprocessingResult:
        """
        Full preprocessing pipeline.

        Steps:
        1. Download original from MinIO
        2. Convert format to WAV
        3. Apply noise reduction
        4. Normalize volume and sample rate
        5. Remove silence via VAD
        6. Upload processed audio

        Args:
            original_path: MinIO path to original audio
            tenant_id: Tenant UUID for storage organization
            content_type: MIME type of original audio

        Returns:
            PreprocessingResult with processed audio path and metadata
        """
        logger.info(
            "Starting audio preprocessing",
            original_path=original_path,
            tenant_id=str(tenant_id),
        )

        # Step 1: Download original
        audio_bytes = self._download_audio(original_path)
        original_size = len(audio_bytes)

        # Step 2: Convert format
        audio, sample_rate = self.format_converter.convert_to_wav(
            audio_bytes, content_type
        )
        original_duration = len(audio) / sample_rate

        logger.info(
            "Format converted",
            original_format=content_type,
            duration_seconds=original_duration,
            sample_rate=sample_rate,
        )

        # Step 3: Noise reduction
        audio = self.noise_reducer.reduce_noise(audio, sample_rate)

        # Step 4: Normalize (volume + resample to 16kHz)
        audio, sample_rate = self.normalizer.normalize(audio, sample_rate)

        # Step 5: VAD - remove silence
        speech_regions = self.vad_processor.detect_speech_regions(audio, sample_rate)
        audio = self.vad_processor.remove_silence(audio, sample_rate)
        processed_duration = len(audio) / sample_rate

        logger.info(
            "Preprocessing complete",
            original_duration=original_duration,
            processed_duration=processed_duration,
            speech_regions_count=len(speech_regions),
        )

        # Calculate speech ratio
        speech_ratio = (
            processed_duration / original_duration if original_duration > 0 else 0
        )
        if speech_ratio < self.config.min_speech_ratio:
            logger.warning(
                "Low speech ratio detected",
                speech_ratio=speech_ratio,
                threshold=self.config.min_speech_ratio,
            )

        # Step 6: Upload processed audio
        processed_path = self._upload_processed(audio, sample_rate, tenant_id)

        return PreprocessingResult(
            processed_audio_path=processed_path,
            original_duration_seconds=original_duration,
            processed_duration_seconds=processed_duration,
            speech_regions_count=len(speech_regions),
            noise_reduction_applied=self.config.noise_reduction_enabled,
            original_format=content_type,
            metadata={
                "original_size_bytes": original_size,
                "speech_ratio": speech_ratio,
                "sample_rate": sample_rate,
                "speech_regions": speech_regions,
            },
        )

    def _download_audio(self, object_path: str) -> bytes:
        """Download audio file from MinIO."""
        response = self.audio_service.client.get_object(
            self.audio_service.bucket,
            object_path,
        )
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def _upload_processed(
        self,
        audio: np.ndarray,
        sample_rate: int,
        tenant_id: uuid.UUID,
    ) -> str:
        """Upload processed audio to MinIO."""
        # Convert to bytes
        buffer = io.BytesIO()
        sf.write(buffer, audio, sample_rate, format="WAV", subtype="PCM_16")
        buffer.seek(0)
        audio_bytes = buffer.read()

        # Upload with processed path
        object_name = f"{tenant_id}/audio/processed/{uuid.uuid4()}.wav"

        self.audio_service.client.put_object(
            self.audio_service.bucket,
            object_name,
            io.BytesIO(audio_bytes),
            length=len(audio_bytes),
            content_type="audio/wav",
        )

        return object_name
