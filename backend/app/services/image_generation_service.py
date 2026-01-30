"""
Image Generation Service using Google Gemini API.

Generates technical illustrations for guided repair steps.
Uses Gemini 2.0 Flash (free tier: 500 images/day at 1024x1024).

Includes Redis-based rate limiting to stay within daily quotas.
"""

import base64
from datetime import date
from typing import Optional

import httpx
import structlog
from redis.asyncio import Redis as AsyncRedis

from app.config import get_settings

logger = structlog.get_logger()

# Daily limit for Gemini free tier
GEMINI_DAILY_LIMIT = 500
RATE_LIMIT_KEY_PREFIX = "gemini_image_calls"


class ImageGenerationService:
    """Generate repair step illustrations using Gemini API."""

    def __init__(self):
        self.settings = get_settings()
        self.api_key = self.settings.GEMINI_API_KEY
        self.model = self.settings.GEMINI_IMAGE_MODEL
        self.timeout = self.settings.GEMINI_IMAGE_TIMEOUT_SECONDS
        self._redis: Optional[AsyncRedis] = None

    @property
    def is_available(self) -> bool:
        return bool(self.api_key)

    async def _get_redis(self) -> AsyncRedis:
        """Lazy-initialize async Redis connection."""
        if self._redis is None:
            self._redis = AsyncRedis.from_url(
                self.settings.REDIS_URL,
                decode_responses=True,
            )
        return self._redis

    async def check_rate_limit(self) -> bool:
        """Check if we're under the daily Gemini image limit. Returns True if allowed."""
        try:
            redis = await self._get_redis()
            key = f"{RATE_LIMIT_KEY_PREFIX}:{date.today().isoformat()}"
            count = await redis.get(key)
            current = int(count) if count else 0
            return current < GEMINI_DAILY_LIMIT
        except Exception as e:
            logger.warning("Redis rate limit check failed, allowing request", error=str(e))
            return True  # Fail open — allow if Redis is down

    async def increment_rate_limit(self) -> int:
        """Increment today's call counter. Returns new count."""
        try:
            redis = await self._get_redis()
            key = f"{RATE_LIMIT_KEY_PREFIX}:{date.today().isoformat()}"
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 86400)  # Expire in 24h
            return count
        except Exception as e:
            logger.warning("Redis rate limit increment failed", error=str(e))
            return 0

    async def get_remaining_quota(self) -> int:
        """Get remaining image generation quota for today."""
        try:
            redis = await self._get_redis()
            key = f"{RATE_LIMIT_KEY_PREFIX}:{date.today().isoformat()}"
            count = await redis.get(key)
            current = int(count) if count else 0
            return max(0, GEMINI_DAILY_LIMIT - current)
        except Exception:
            return GEMINI_DAILY_LIMIT  # Assume full quota if Redis down

    async def generate_step_image(
        self,
        prompt: str,
        step_id: str = "",
    ) -> Optional[bytes]:
        """
        Generate a technical illustration using Gemini API.

        Checks Redis rate limit before calling API.

        Args:
            prompt: Description of what to illustrate
            step_id: Identifier for logging

        Returns:
            PNG image bytes, or None if generation fails or rate limited
        """
        if not self.is_available:
            logger.warning("Gemini API key not configured, skipping image generation")
            return None

        # Check rate limit before calling API
        if not await self.check_rate_limit():
            logger.warning(
                "Gemini daily rate limit reached, skipping image generation",
                step_id=step_id,
                limit=GEMINI_DAILY_LIMIT,
            )
            return None

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )

        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                f"Generate a clear technical illustration: {prompt}\n\n"
                                "Style: Clean technical diagram with labels. "
                                "White background. Professional automotive service manual style. "
                                "Show the correct tool being used on the correct part. "
                                "Include arrows pointing to key components. "
                                "No text watermarks."
                            )
                        }
                    ]
                }
            ],
            "generationConfig": {
                "responseModalities": ["TEXT", "IMAGE"],
            },
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)

                if response.status_code != 200:
                    logger.error(
                        "Gemini image API error",
                        step_id=step_id,
                        status=response.status_code,
                        body=response.text[:500],
                    )
                    return None

                data = response.json()

                # Extract image from response
                candidates = data.get("candidates", [])
                if not candidates:
                    logger.warning("No candidates in Gemini response", step_id=step_id)
                    return None

                parts = candidates[0].get("content", {}).get("parts", [])
                for part in parts:
                    inline_data = part.get("inlineData")
                    if inline_data and inline_data.get("mimeType", "").startswith("image/"):
                        image_bytes = base64.b64decode(inline_data["data"])
                        # Increment rate limit counter on success
                        count = await self.increment_rate_limit()
                        logger.info(
                            "Generated step image",
                            step_id=step_id,
                            size_bytes=len(image_bytes),
                            daily_usage=count,
                        )
                        return image_bytes

                logger.warning("No image found in Gemini response", step_id=step_id)
                return None

        except httpx.TimeoutException:
            logger.error("Gemini image generation timed out", step_id=step_id)
            return None
        except Exception as e:
            logger.error(
                "Gemini image generation failed",
                step_id=step_id,
                error=str(e),
            )
            return None

    def build_step_prompt(self, step: dict, vehicle_context: str) -> str:
        """
        Build an image generation prompt for a repair step.

        If the LLM already provided an image_prompt, use that.
        Otherwise, construct one from step data.
        """
        # Use LLM-generated prompt if available (more specific)
        if step.get("image_prompt"):
            return f"{step['image_prompt']} Vehicle: {vehicle_context}."

        # Fallback: construct from step fields
        title = step.get("title", "repair step")
        tool = step.get("tool_required", "")
        instruction = step.get("instruction", "")

        prompt = f"Automotive technician performing: {title}."
        if tool:
            prompt += f" Using tool: {tool}."
        if instruction:
            # Take first sentence of instruction for context
            first_sentence = instruction.split(".")[0]
            prompt += f" {first_sentence}."
        prompt += f" On vehicle: {vehicle_context}."

        return prompt
