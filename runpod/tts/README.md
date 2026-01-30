# XTTS-v2 TTS on RunPod Serverless

This directory contains the files needed to deploy Coqui XTTS-v2 as a RunPod serverless endpoint.

## Deployment Steps

### Option A: Build and Push Docker Image

1. **Build the Docker image locally:**
   ```bash
   cd runpod/tts
   docker build -t your-dockerhub-username/xtts-v2-runpod:latest .
   ```

2. **Push to Docker Hub:**
   ```bash
   docker login
   docker push your-dockerhub-username/xtts-v2-runpod:latest
   ```

3. **Create RunPod Serverless Endpoint:**
   - Go to [RunPod Console](https://www.runpod.io/console/serverless)
   - Click "New Endpoint"
   - Select "Custom" template
   - Enter your Docker image: `your-dockerhub-username/xtts-v2-runpod:latest`
   - Select GPU: **RTX 3090 or RTX 4090** (24GB VRAM recommended)
   - Set **Active Workers**: 0 (scale to zero)
   - Set **Max Workers**: 2-3
   - Set **Idle Timeout**: 60 seconds
   - Click "Deploy"

### Option B: Use GitHub Container Registry

1. **Create a GitHub repo** with this Dockerfile
2. **Set up GitHub Actions** to build and push to ghcr.io
3. **Use the ghcr.io image** in RunPod

## API Usage

### Request Format
```json
{
  "input": {
    "text": "Namaste! Welcome to our service center.",
    "language": "hi",
    "speed": 1.0
  }
}
```

### Response Format
```json
{
  "audio": "<base64 encoded WAV>",
  "sample_rate": 24000,
  "format": "wav"
}
```

### Supported Languages
- `en` - English
- `hi` - Hindi
- `es` - Spanish
- `fr` - French
- `de` - German
- `it` - Italian
- `pt` - Portuguese
- `pl` - Polish
- `tr` - Turkish
- `ru` - Russian
- `nl` - Dutch
- `cs` - Czech
- `ar` - Arabic
- `zh-cn` - Chinese
- `ja` - Japanese
- `ko` - Korean
- `hu` - Hungarian

## Testing Locally

```bash
# Build
docker build -t xtts-test .

# Run
docker run --gpus all -p 8000:8000 xtts-test

# Test with curl
curl -X POST http://localhost:8000/runsync \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "Hello world", "language": "en"}}'
```

## Calling from Python

```python
import httpx
import base64

async def synthesize_speech(text: str, language: str = "hi"):
    endpoint_url = "https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/runsync"
    api_key = "YOUR_RUNPOD_API_KEY"

    response = await httpx.AsyncClient().post(
        endpoint_url,
        json={"input": {"text": text, "language": language}},
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=30.0
    )

    result = response.json()
    if result.get("status") == "COMPLETED":
        audio_bytes = base64.b64decode(result["output"]["audio"])
        return audio_bytes
    else:
        raise Exception(f"TTS failed: {result}")
```

## Cost Estimation

- **GPU**: RTX 3090 (~$0.44/hr) or RTX 4090 (~$0.69/hr)
- **Average request time**: 2-5 seconds
- **Cost per request**: ~$0.0003 - $0.001

With scale-to-zero, you only pay when the endpoint is actively processing requests.

## Adding a Default Speaker Voice

To have a consistent default voice, add a `default_speaker.wav` file:

1. Record or find a 5-10 second audio sample of the voice you want
2. Save it as `default_speaker.wav` in this directory
3. Uncomment the COPY line in Dockerfile
4. Rebuild and redeploy

## Troubleshooting

### Out of Memory
- Use a GPU with more VRAM (24GB+ recommended)
- Reduce max concurrent requests

### Slow Cold Starts
- The first request after idle will take 30-60 seconds
- Keep at least 1 active worker to avoid cold starts (costs more)

### Audio Quality Issues
- Try different speaker reference audio
- Adjust the `speed` parameter
- Ensure text is properly formatted
