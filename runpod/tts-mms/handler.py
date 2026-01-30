"""
RunPod Serverless Handler for Meta MMS-TTS

Lighter alternative to XTTS-v2 for Hindi/English TTS.
Faster cold starts and lower VRAM requirements.
"""

import runpod
import torch
import base64
import io
import scipy.io.wavfile as wavfile
from transformers import VitsModel, AutoTokenizer
import numpy as np

# Global model instances
models = {}
tokenizers = {}

# Language to model mapping
LANGUAGE_MODELS = {
    "hi": "facebook/mms-tts-hin",  # Hindi
    "en": "facebook/mms-tts-eng",  # English
    "ta": "facebook/mms-tts-tam",  # Tamil
    "te": "facebook/mms-tts-tel",  # Telugu
    "bn": "facebook/mms-tts-ben",  # Bengali
    "mr": "facebook/mms-tts-mar",  # Marathi
    "gu": "facebook/mms-tts-guj",  # Gujarati
    "kn": "facebook/mms-tts-kan",  # Kannada
    "ml": "facebook/mms-tts-mal",  # Malayalam
    "pa": "facebook/mms-tts-pan",  # Punjabi
}


def load_model(language: str):
    """Load the MMS-TTS model for the specified language."""
    global models, tokenizers

    if language not in models:
        model_name = LANGUAGE_MODELS.get(language, LANGUAGE_MODELS["en"])
        print(f"Loading MMS-TTS model for {language}: {model_name}")

        device = "cuda" if torch.cuda.is_available() else "cpu"

        tokenizers[language] = AutoTokenizer.from_pretrained(model_name)
        models[language] = VitsModel.from_pretrained(model_name).to(device)

        print(f"Model loaded on {device}")

    return models[language], tokenizers[language]


def handler(job):
    """
    RunPod handler for TTS requests.

    Input:
        {
            "input": {
                "text": "Namaste, aap kaise hain?",
                "language": "hi",
                "speed": 1.0
            }
        }

    Output:
        {
            "audio": "<base64 encoded wav>",
            "sample_rate": 16000
        }
    """
    try:
        job_input = job["input"]

        # Extract parameters
        text = job_input.get("text", "")
        language = job_input.get("language", "hi")
        speed = job_input.get("speed", 1.0)

        if not text:
            return {"error": "No text provided"}

        # Validate language
        if language not in LANGUAGE_MODELS:
            return {"error": f"Unsupported language: {language}. Supported: {list(LANGUAGE_MODELS.keys())}"}

        # Load model
        model, tokenizer = load_model(language)
        device = next(model.parameters()).device

        print(f"Generating speech for: {text[:50]}... (lang={language})")

        # Tokenize
        inputs = tokenizer(text, return_tensors="pt").to(device)

        # Generate audio
        with torch.no_grad():
            output = model(**inputs).waveform

        # Convert to numpy
        waveform = output.squeeze().cpu().numpy()

        # Apply speed adjustment if needed
        if speed != 1.0:
            # Simple resampling for speed adjustment
            original_length = len(waveform)
            new_length = int(original_length / speed)
            indices = np.linspace(0, original_length - 1, new_length).astype(int)
            waveform = waveform[indices]

        # Normalize to int16 range
        waveform = (waveform * 32767).astype(np.int16)

        # Convert to WAV bytes
        buffer = io.BytesIO()
        wavfile.write(buffer, model.config.sampling_rate, waveform)
        audio_bytes = buffer.getvalue()

        # Encode to base64
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

        return {
            "audio": audio_b64,
            "sample_rate": model.config.sampling_rate,
            "format": "wav"
        }

    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}


# For local testing
if __name__ == "__main__":
    test_input = {
        "input": {
            "text": "Namaste! Aap kaise hain?",
            "language": "hi"
        }
    }
    result = handler(test_input)
    print(f"Result keys: {result.keys()}")
    if "audio" in result:
        print(f"Audio length: {len(result['audio'])} chars (base64)")
        # Save to file for testing
        audio_bytes = base64.b64decode(result['audio'])
        with open("test_output.wav", "wb") as f:
            f.write(audio_bytes)
        print("Saved to test_output.wav")
    else:
        print(f"Error: {result.get('error')}")


# RunPod serverless entry point
runpod.serverless.start({"handler": handler})
