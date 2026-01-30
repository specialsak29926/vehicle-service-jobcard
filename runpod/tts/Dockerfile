# RunPod Serverless Dockerfile for Coqui XTTS-v2
FROM runpod/pytorch:2.1.0-py3.10-cuda11.8.0-devel-ubuntu22.04

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    espeak-ng \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir \
    runpod \
    TTS \
    torch \
    torchaudio \
    numpy \
    scipy

# Pre-download the XTTS-v2 model during build (faster cold starts)
RUN python -c "from TTS.api import TTS; TTS('tts_models/multilingual/multi-dataset/xtts_v2')"

# Copy handler
COPY handler.py /app/handler.py

# Copy default speaker audio (optional - for default voice)
# You can add your own default_speaker.wav file
# COPY default_speaker.wav /app/default_speaker.wav

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Start the handler
CMD ["python", "-u", "/app/handler.py"]
