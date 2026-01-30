# RunPod Serverless Dockerfile for Meta MMS-TTS
# Lighter alternative to XTTS-v2

FROM runpod/pytorch:2.1.0-py3.10-cuda11.8.0-devel-ubuntu22.04

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir \
    runpod \
    torch \
    torchaudio \
    transformers \
    scipy \
    numpy

# Pre-download Hindi and English models during build
RUN python -c "from transformers import VitsModel, AutoTokenizer; \
    VitsModel.from_pretrained('facebook/mms-tts-hin'); \
    AutoTokenizer.from_pretrained('facebook/mms-tts-hin'); \
    VitsModel.from_pretrained('facebook/mms-tts-eng'); \
    AutoTokenizer.from_pretrained('facebook/mms-tts-eng')"

# Copy handler
COPY handler.py /app/handler.py

ENV PYTHONUNBUFFERED=1

CMD ["python", "-u", "/app/handler.py"]
