"""
RunPod Serverless Handler for Coqui XTTS-v2 TTS

Converts text to speech with support for Hindi/English (Hinglish).
"""

import runpod
import torch
import base64
import io
import os
from TTS.api import TTS

# Global model instance (loaded once on cold start)
tts_model = None

def load_model():
    """Load the XTTS-v2 model."""
    global tts_model
    if tts_model is None:
        print("Loading XTTS-v2 model...")
        # Use GPU if available
        device = "cuda" if torch.cuda.is_available() else "cpu"

        # Load XTTS-v2 model
        tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
        print(f"Model loaded on {device}")

    return tts_model


def handler(job):
    """
    RunPod handler for TTS requests.

    Input:
        {
            "input": {
                "text": "Hello, how are you?",
                "language": "en",  # "en", "hi", "es", etc.
                "speaker_wav": null,  # Optional: base64 encoded reference audio for voice cloning
                "speed": 1.0  # Speech speed multiplier
            }
        }

    Output:
        {
            "audio": "<base64 encoded wav>",
            "sample_rate": 24000
        }
    """
    try:
        job_input = job["input"]

        # Extract parameters
        text = job_input.get("text", "")
        language = job_input.get("language", "en")
        speed = job_input.get("speed", 1.0)
        speaker_wav_b64 = job_input.get("speaker_wav")

        if not text:
            return {"error": "No text provided"}

        # Load model
        model = load_model()

        # Handle speaker reference for voice cloning
        speaker_wav_path = None
        if speaker_wav_b64:
            # Decode base64 speaker reference
            speaker_wav_bytes = base64.b64decode(speaker_wav_b64)
            speaker_wav_path = "/tmp/speaker_ref.wav"
            with open(speaker_wav_path, "wb") as f:
                f.write(speaker_wav_bytes)
        else:
            # Use default speaker (you can add a default reference audio)
            # For now, we'll use the model's default
            speaker_wav_path = None

        # Generate speech
        print(f"Generating speech for: {text[:50]}... (lang={language})")

        # Output to bytes buffer
        output_path = "/tmp/output.wav"

        if speaker_wav_path:
            # With voice cloning
            model.tts_to_file(
                text=text,
                file_path=output_path,
                speaker_wav=speaker_wav_path,
                language=language,
                speed=speed
            )
        else:
            # Without voice cloning - use model's default speaker
            # XTTS needs a speaker reference, so we'll use a pre-saved one
            default_speaker = os.environ.get("DEFAULT_SPEAKER_WAV", "/app/default_speaker.wav")
            if os.path.exists(default_speaker):
                model.tts_to_file(
                    text=text,
                    file_path=output_path,
                    speaker_wav=default_speaker,
                    language=language,
                    speed=speed
                )
            else:
                # Fallback: use model's internal speaker embedding if available
                model.tts_to_file(
                    text=text,
                    file_path=output_path,
                    language=language,
                    speed=speed
                )

        # Read output and encode to base64
        with open(output_path, "rb") as f:
            audio_bytes = f.read()

        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

        return {
            "audio": audio_b64,
            "sample_rate": 24000,
            "format": "wav"
        }

    except Exception as e:
        print(f"Error: {str(e)}")
        return {"error": str(e)}


# For local testing
if __name__ == "__main__":
    # Test the handler locally
    test_input = {
        "input": {
            "text": "Namaste! Aap kaise hain? Welcome to our service center.",
            "language": "hi"
        }
    }
    result = handler(test_input)
    print(f"Result keys: {result.keys()}")
    if "audio" in result:
        print(f"Audio length: {len(result['audio'])} chars (base64)")
    else:
        print(f"Error: {result.get('error')}")


# RunPod serverless entry point
runpod.serverless.start({"handler": handler})
