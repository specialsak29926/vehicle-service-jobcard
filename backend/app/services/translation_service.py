"""
Translation Service using Open-Source LLM on RunPod.

Converts Hinglish (Hindi-English mix) transcripts to English
using models like IndicTrans2, NLLB, or Mistral hosted on RunPod.
"""

import time
from typing import Optional
from uuid import UUID

import httpx
import structlog

from app.config import get_settings

logger = structlog.get_logger()


class TranslationService:
    """
    Translation service using open-source LLM hosted on RunPod.

    Supports:
    - RunPod Serverless endpoints
    - vLLM/TGI inference servers on RunPod GPU pods
    """

    def __init__(self):
        self.settings = get_settings()
        self.endpoint_url = self.settings.RUNPOD_ENDPOINT_URL
        self.api_key = self.settings.RUNPOD_API_KEY
        self.model_type = self.settings.TRANSLATION_MODEL_TYPE

    def translate_hinglish_to_english(
        self,
        hinglish_text: str,
        job_card_id: Optional[UUID] = None,
    ) -> str:
        """
        Translate Hinglish text to English.

        Args:
            hinglish_text: Input text in Hinglish (Hindi-English mix)
            job_card_id: Optional job card ID for logging

        Returns:
            Translated English text
        """
        if not hinglish_text or not hinglish_text.strip():
            return ""

        logger.info(
            "Starting Hinglish to English translation",
            input_length=len(hinglish_text),
            job_card_id=str(job_card_id) if job_card_id else None,
        )

        start_time = time.time()

        try:
            # Choose translation method based on model type
            if self.model_type == "indictrans2":
                result = self._translate_with_indictrans2(hinglish_text)
            elif self.model_type == "nllb":
                result = self._translate_with_nllb(hinglish_text)
            else:
                # Default: Use instruction-tuned LLM (Mistral, LLaMA, etc.)
                result = self._translate_with_llm(hinglish_text)

            elapsed_ms = int((time.time() - start_time) * 1000)

            logger.info(
                "Translation complete",
                input_length=len(hinglish_text),
                output_length=len(result),
                elapsed_ms=elapsed_ms,
                job_card_id=str(job_card_id) if job_card_id else None,
            )

            return result

        except Exception as e:
            logger.error(
                "Translation failed",
                error=str(e),
                job_card_id=str(job_card_id) if job_card_id else None,
            )
            # Return original text if translation fails
            return hinglish_text

    def _translate_with_llm(self, text: str) -> str:
        """
        Translate using instruction-tuned LLM (Mistral, LLaMA, etc.).

        Works with vLLM or TGI servers on RunPod.
        """
        prompt = self._build_translation_prompt(text)

        # Check if using RunPod Serverless or direct vLLM/TGI endpoint
        if "/runsync" in self.endpoint_url or "/run" in self.endpoint_url:
            return self._call_runpod_serverless(prompt)
        else:
            return self._call_vllm_endpoint(prompt)

    def _translate_with_indictrans2(self, text: str) -> str:
        """
        Translate using IndicTrans2 model (AI4Bharat).

        Best for Indian language translation.
        Expects IndicTrans2 deployed on RunPod.
        """
        payload = {
            "input": text,
            "source_language": "hin_Deva",  # Hindi (can handle Hinglish)
            "target_language": "eng_Latn",  # English
        }

        return self._call_runpod_serverless(payload, is_translation_model=True)

    def _translate_with_nllb(self, text: str) -> str:
        """
        Translate using Meta's NLLB-200 model.

        Supports 200+ languages including Hindi.
        """
        payload = {
            "input": text,
            "src_lang": "hin_Deva",
            "tgt_lang": "eng_Latn",
        }

        return self._call_runpod_serverless(payload, is_translation_model=True)

    def _build_translation_prompt(self, text: str) -> str:
        """Build prompt for instruction-tuned LLM translation."""
        return f"""You are a translator specializing in Indian languages.
Translate the following Hinglish (Hindi-English mixed) text to proper English.

Important:
- Keep technical automotive terms in English
- Preserve the meaning accurately
- Output ONLY the English translation, nothing else

Hinglish text:
{text}

English translation:"""

    def _call_runpod_serverless(
        self,
        payload: dict | str,
        is_translation_model: bool = False,
    ) -> str:
        """
        Call RunPod Serverless endpoint.

        Handles both sync (/runsync) and async (/run) endpoints.
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Build request body based on model type
        if is_translation_model:
            body = {"input": payload}
        else:
            # For LLM models (vLLM serverless)
            body = {
                "input": {
                    "prompt": payload,
                    "max_tokens": 1024,
                    "temperature": 0.1,  # Low temperature for translation
                    "stop": ["\n\n", "Hinglish text:", "---"],
                }
            }

        try:
            with httpx.Client(timeout=120) as client:
                response = client.post(
                    self.endpoint_url,
                    headers=headers,
                    json=body,
                )
                response.raise_for_status()
                result = response.json()

                # Handle RunPod response format
                if "output" in result:
                    output = result["output"]
                    # Handle different output formats
                    if isinstance(output, str):
                        return output.strip()
                    elif isinstance(output, dict):
                        # vLLM format
                        if "text" in output:
                            return output["text"].strip()
                        elif "generated_text" in output:
                            return output["generated_text"].strip()
                        elif "translation" in output:
                            return output["translation"].strip()
                    elif isinstance(output, list) and len(output) > 0:
                        # Multiple outputs, take first
                        first = output[0]
                        if isinstance(first, str):
                            return first.strip()
                        elif isinstance(first, dict) and "text" in first:
                            return first["text"].strip()

                # Fallback: check for status
                if result.get("status") == "IN_QUEUE":
                    # Async endpoint - need to poll
                    return self._poll_runpod_result(result.get("id"))

                logger.warning("Unexpected RunPod response format", response=result)
                return ""

        except httpx.HTTPError as e:
            logger.error("RunPod API call failed", error=str(e))
            raise TranslationError(f"RunPod API call failed: {e}")

    def _call_vllm_endpoint(self, prompt: str) -> str:
        """
        Call vLLM or TGI server directly (OpenAI-compatible API).

        For RunPod GPU pods running vLLM/TGI with OpenAI-compatible endpoint.
        """
        headers = {
            "Content-Type": "application/json",
        }

        # Add API key if configured
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        # OpenAI-compatible chat completion format
        body = {
            "model": self.settings.TRANSLATION_MODEL_NAME,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a translator. Translate Hinglish to English accurately. Output only the translation.",
                },
                {
                    "role": "user",
                    "content": f"Translate to English:\n{prompt}",
                },
            ],
            "max_tokens": 1024,
            "temperature": 0.1,
        }

        try:
            # vLLM/TGI usually exposes /v1/chat/completions
            endpoint = self.endpoint_url
            if not endpoint.endswith("/v1/chat/completions"):
                endpoint = endpoint.rstrip("/") + "/v1/chat/completions"

            with httpx.Client(timeout=120) as client:
                response = client.post(
                    endpoint,
                    headers=headers,
                    json=body,
                )
                response.raise_for_status()
                result = response.json()

                # OpenAI format response
                if "choices" in result and len(result["choices"]) > 0:
                    message = result["choices"][0].get("message", {})
                    return message.get("content", "").strip()

                logger.warning("Unexpected vLLM response format", response=result)
                return ""

        except httpx.HTTPError as e:
            logger.error("vLLM API call failed", error=str(e))
            raise TranslationError(f"vLLM API call failed: {e}")

    def _poll_runpod_result(self, job_id: str, max_wait: int = 120) -> str:
        """
        Poll RunPod async job for result.

        Args:
            job_id: RunPod job ID
            max_wait: Maximum wait time in seconds
        """
        status_url = self.endpoint_url.replace("/run", "/status") + f"/{job_id}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        start = time.time()
        while time.time() - start < max_wait:
            try:
                with httpx.Client(timeout=30) as client:
                    response = client.get(status_url, headers=headers)
                    response.raise_for_status()
                    result = response.json()

                    status = result.get("status")
                    if status == "COMPLETED":
                        output = result.get("output", "")
                        if isinstance(output, str):
                            return output.strip()
                        elif isinstance(output, dict) and "text" in output:
                            return output["text"].strip()
                        return str(output)
                    elif status in ("FAILED", "CANCELLED"):
                        raise TranslationError(f"RunPod job {status}: {result.get('error')}")

                    # Still processing, wait and retry
                    time.sleep(2)

            except httpx.HTTPError as e:
                logger.warning("Poll request failed, retrying", error=str(e))
                time.sleep(2)

        raise TranslationError(f"RunPod job timed out after {max_wait}s")


class TranslationError(Exception):
    """Exception raised for translation errors."""
    pass
