from pydantic import BaseModel


class AudioPreprocessingConfig(BaseModel):
    """Configuration for audio preprocessing pipeline.

    Optimized for Hinglish (Hindi-English mixed) service center recordings
    in garage environments with engine/machinery noise.
    """

    # Target format settings
    target_sample_rate: int = 16000  # Standard for most STT models
    target_channels: int = 1  # Mono
    target_bit_depth: int = 16

    # Noise reduction settings
    noise_reduction_enabled: bool = True
    noise_reduction_strength: float = 1.2  # Slightly aggressive for garage noise
    noise_reduction_stationary: bool = True  # For engine/machinery noise

    # Normalization settings
    target_db: float = -20.0  # Target loudness in dB

    # VAD settings
    vad_enabled: bool = True
    vad_aggressiveness: int = 2  # 0-3, higher = more aggressive (2 is good for Hinglish)
    min_speech_duration_ms: int = 300
    padding_ms: int = 150  # Extra padding for Hindi syllables

    # Processing limits
    max_output_duration_seconds: int = 600  # 10 minutes max
    min_speech_ratio: float = 0.1  # Warn if less than 10% speech
