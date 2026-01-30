"""
VLM Service - Vision Language Model for analyzing vehicle images.

Uses Qwen-VL on RunPod for:
1. Analyzing vehicle damage and wear
2. Identifying visible parts and their condition
3. Detecting safety concerns
4. Providing visual context for LLM diagnosis
"""

import json
import time
import base64
import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from uuid import UUID

import httpx
import structlog
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.ai_diagnosis import AIDiagnosisLog

settings = get_settings()
logger = structlog.get_logger()


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class DamageDescription:
    """Description of visible damage."""
    description: str
    location: Optional[str] = None
    severity: str = "medium"  # low, medium, high, critical
    confidence: float = 0.0


@dataclass
class VisiblePart:
    """A part visible in the image."""
    part_name: str
    condition: str  # good, worn, damaged, missing
    notes: Optional[str] = None


@dataclass
class VisualAnalysis:
    """Complete visual analysis result from VLM."""
    damage_descriptions: List[DamageDescription] = field(default_factory=list)
    visible_parts: List[VisiblePart] = field(default_factory=list)
    severity_indicators: List[str] = field(default_factory=list)
    safety_concerns: List[str] = field(default_factory=list)
    recommended_checks: List[str] = field(default_factory=list)
    overall_condition: str = "unknown"  # good, fair, poor, critical
    confidence: float = 0.0
    raw_response: str = ""


class VLMError(Exception):
    """Exception raised for VLM service errors."""
    pass


# =============================================================================
# VLM Prompts
# =============================================================================

VLM_ANALYSIS_SYSTEM = """You are an expert automotive technician analyzing vehicle images.
Examine each image carefully and identify:
1. Visible damage (dents, scratches, rust, cracks, leaks)
2. Parts condition (worn, damaged, missing components)
3. Safety concerns requiring immediate attention
4. Recommended inspection areas

You MUST output ONLY valid JSON in this format:
{
  "damage_descriptions": [
    {"description": "...", "location": "...", "severity": "low/medium/high/critical", "confidence": 0.9}
  ],
  "visible_parts": [
    {"part_name": "...", "condition": "good/worn/damaged/missing", "notes": "..."}
  ],
  "severity_indicators": ["list of concerning signs"],
  "safety_concerns": ["immediate safety issues"],
  "recommended_checks": ["areas requiring further inspection"],
  "overall_condition": "good/fair/poor/critical",
  "confidence": 0.85
}"""

VLM_ANALYSIS_USER_WITH_CONTEXT = """Vehicle: {vehicle_make} {vehicle_model} ({vehicle_year})
Mileage: {vehicle_mileage} km

Customer complaint context:
{complaint_context}

Analyze the attached image(s) focusing on:
1. Visual evidence that supports or contradicts the customer's complaint
2. Additional damage or wear not mentioned by the customer
3. Parts that appear worn or need replacement
4. Any safety concerns visible in the images

Output your analysis as JSON."""

VLM_ANALYSIS_USER_NO_CONTEXT = """Vehicle: {vehicle_make} {vehicle_model} ({vehicle_year})
Mileage: {vehicle_mileage} km

Analyze the attached image(s) and identify:
1. All visible damage (dents, scratches, rust, cracks, leaks)
2. Parts and their condition (tires, brakes, belts, etc.)
3. Any safety concerns
4. Recommended areas for further inspection

Output your analysis as JSON."""


# =============================================================================
# VLM Service Class
# =============================================================================

class VLMService:
    """Vision Language Model service for analyzing vehicle images."""

    def __init__(self, db: Optional[Session] = None):
        self.db = db
        self.endpoint_url = settings.RUNPOD_VLM_ENDPOINT_URL
        self.api_key = settings.RUNPOD_VLM_API_KEY or settings.RUNPOD_API_KEY
        self.model_name = settings.RUNPOD_VLM_MODEL_NAME
        self.max_tokens = settings.VLM_MAX_TOKENS
        self.temperature = settings.VLM_TEMPERATURE
        self.timeout = settings.VLM_TIMEOUT_SECONDS

        if not self.endpoint_url:
            logger.warning("VLM endpoint URL not configured")

    def _encode_image_to_base64(self, image_bytes: bytes) -> str:
        """Encode image bytes to base64 string."""
        return base64.b64encode(image_bytes).decode("utf-8")

    def _get_image_media_type(self, content_type: str) -> str:
        """Get media type for base64 data URL."""
        type_map = {
            "image/jpeg": "image/jpeg",
            "image/png": "image/png",
            "image/webp": "image/webp",
            "image/heic": "image/heic",
            "image/heif": "image/heif",
        }
        return type_map.get(content_type, "image/jpeg")

    def analyze_images(
        self,
        images: List[Dict[str, Any]],  # [{"content": bytes, "content_type": str}, ...]
        vehicle_info: Dict[str, Any],
        complaint_context: Optional[str] = None,
        job_card_id: Optional[UUID] = None,
    ) -> VisualAnalysis:
        """
        Analyze vehicle images using VLM.

        Args:
            images: List of image dicts with 'content' (bytes) and 'content_type' (str)
            vehicle_info: Dict with make, model, year, mileage
            complaint_context: Optional customer complaint text for context
            job_card_id: Optional job card ID for logging

        Returns:
            VisualAnalysis with findings
        """
        if not self.endpoint_url:
            logger.warning("VLM endpoint not configured, skipping image analysis")
            return VisualAnalysis(raw_response="VLM not configured")

        if not images:
            return VisualAnalysis(raw_response="No images provided")

        # Build user message with or without context
        if complaint_context:
            user_message = VLM_ANALYSIS_USER_WITH_CONTEXT.format(
                vehicle_make=vehicle_info.get("make", "Unknown"),
                vehicle_model=vehicle_info.get("model", "Unknown"),
                vehicle_year=vehicle_info.get("year", "Unknown"),
                vehicle_mileage=vehicle_info.get("mileage", "Unknown"),
                complaint_context=complaint_context,
            )
        else:
            user_message = VLM_ANALYSIS_USER_NO_CONTEXT.format(
                vehicle_make=vehicle_info.get("make", "Unknown"),
                vehicle_model=vehicle_info.get("model", "Unknown"),
                vehicle_year=vehicle_info.get("year", "Unknown"),
                vehicle_mileage=vehicle_info.get("mileage", "Unknown"),
            )

        # Call VLM
        response_text = self._call_vlm(
            system_message=VLM_ANALYSIS_SYSTEM,
            user_message=user_message,
            images=images,
            template_name="visual_analysis",
            job_card_id=job_card_id,
        )

        # Parse response
        return self._parse_visual_analysis(response_text)

    def _call_vlm(
        self,
        system_message: str,
        user_message: str,
        images: List[Dict[str, Any]],
        template_name: str,
        job_card_id: Optional[UUID] = None,
    ) -> str:
        """Call VLM via RunPod with logging."""

        start_time = time.time()
        error_msg = None
        success = True
        response_text = ""
        tokens_input = 0
        tokens_output = 0

        # Build prompt for logging (without base64 images)
        full_prompt = f"System: {system_message}\n\nUser: {user_message}\n\n[{len(images)} image(s) attached]"

        try:
            response_text = self._call_runpod_vlm(system_message, user_message, images)

            logger.info(
                "VLM API call successful",
                template=template_name,
                model=self.model_name,
                image_count=len(images),
                response_length=len(response_text),
            )

        except Exception as e:
            error_msg = str(e)
            success = False
            logger.error("VLM API call failed", error=error_msg, template=template_name)
            raise

        finally:
            latency_ms = int((time.time() - start_time) * 1000)

            # Log to database
            if self.db and job_card_id:
                log = AIDiagnosisLog(
                    job_card_id=job_card_id,
                    prompt_template=f"vlm_{template_name}",
                    prompt_text=full_prompt,
                    response_text=response_text or "",
                    model_used=f"vlm:{self.model_name}",
                    tokens_input=tokens_input,
                    tokens_output=tokens_output,
                    latency_ms=latency_ms,
                    success=success,
                    error_message=error_msg,
                )
                self.db.add(log)
                self.db.commit()

        return response_text

    def _call_runpod_vlm(
        self,
        system_message: str,
        user_message: str,
        images: List[Dict[str, Any]],
    ) -> str:
        """Call RunPod Serverless endpoint with images."""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Build content array for Qwen-VL format
        # Qwen-VL expects images in the user message content
        user_content = []

        # Add images first
        for img in images:
            img_base64 = self._encode_image_to_base64(img["content"])
            media_type = self._get_image_media_type(img.get("content_type", "image/jpeg"))

            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{media_type};base64,{img_base64}"
                }
            })

        # Add text message
        user_content.append({
            "type": "text",
            "text": user_message
        })

        # Build request for vLLM VLM serverless
        body = {
            "input": {
                "messages": [
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_content},
                ],
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
            }
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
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
                    if isinstance(output, str):
                        return output.strip()
                    elif isinstance(output, dict):
                        if "text" in output:
                            return output["text"].strip()
                        if "choices" in output:
                            choices = output["choices"]
                            if choices and len(choices) > 0:
                                message = choices[0].get("message", {})
                                return message.get("content", "").strip()
                    elif isinstance(output, list) and len(output) > 0:
                        first = output[0]
                        if isinstance(first, str):
                            return first.strip()
                        elif isinstance(first, dict):
                            if "text" in first:
                                return first["text"].strip()

                # Check for async status
                if result.get("status") == "IN_QUEUE":
                    return self._poll_runpod_result(result.get("id"))

                logger.warning("Unexpected VLM response format", response=result)
                return ""

        except httpx.HTTPError as e:
            logger.error("VLM API call failed", error=str(e))
            raise VLMError(f"VLM API call failed: {e}")

    def _poll_runpod_result(self, job_id: str, max_wait: int = 180) -> str:
        """Poll RunPod async job for result."""

        status_url = self.endpoint_url.replace("/run", "/status").rstrip("/") + f"/{job_id}"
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
                        elif isinstance(output, dict):
                            if "text" in output:
                                return output["text"].strip()
                            if "choices" in output:
                                choices = output["choices"]
                                if choices:
                                    return choices[0].get("message", {}).get("content", "").strip()
                        return str(output)

                    elif status in ("FAILED", "CANCELLED"):
                        raise VLMError(f"VLM job {job_id} {status.lower()}")

                    # Still in queue, wait
                    time.sleep(2)

            except httpx.HTTPError as e:
                logger.error("Failed to poll VLM job status", error=str(e), job_id=job_id)
                time.sleep(2)

        raise VLMError(f"VLM job {job_id} timed out after {max_wait} seconds")

    def _extract_json(self, text: str) -> Optional[dict]:
        """Extract JSON from LLM response text."""
        # Try to find JSON in markdown code blocks
        code_block_pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
        match = re.search(code_block_pattern, text)
        if match:
            text = match.group(1)

        # Try to find raw JSON
        json_pattern = r"(\{[\s\S]*\})"
        match = re.search(json_pattern, text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        return None

    def _parse_visual_analysis(self, response_text: str) -> VisualAnalysis:
        """Parse VLM response into VisualAnalysis object."""

        result = VisualAnalysis(raw_response=response_text)

        try:
            data = self._extract_json(response_text)
            if not data:
                logger.warning("Failed to extract JSON from VLM response")
                return result

            # Parse damage descriptions
            for damage in data.get("damage_descriptions", []):
                if isinstance(damage, dict):
                    result.damage_descriptions.append(DamageDescription(
                        description=damage.get("description", ""),
                        location=damage.get("location"),
                        severity=damage.get("severity", "medium"),
                        confidence=float(damage.get("confidence", 0.0)),
                    ))

            # Parse visible parts
            for part in data.get("visible_parts", []):
                if isinstance(part, dict):
                    result.visible_parts.append(VisiblePart(
                        part_name=part.get("part_name", ""),
                        condition=part.get("condition", "unknown"),
                        notes=part.get("notes"),
                    ))

            # Parse lists
            result.severity_indicators = data.get("severity_indicators", [])
            result.safety_concerns = data.get("safety_concerns", [])
            result.recommended_checks = data.get("recommended_checks", [])

            # Parse overall
            result.overall_condition = data.get("overall_condition", "unknown")
            result.confidence = float(data.get("confidence", 0.0))

        except Exception as e:
            logger.error("Failed to parse VLM response", error=str(e))

        return result


def format_visual_analysis_for_llm(analysis: VisualAnalysis) -> str:
    """
    Format VLM analysis results for inclusion in LLM problem extraction prompt.

    Args:
        analysis: VisualAnalysis from VLM

    Returns:
        Formatted string for LLM context
    """
    parts = ["[Visual Inspection Findings]"]

    if analysis.damage_descriptions:
        damage_texts = [
            f"- {d.description} ({d.severity} severity)"
            + (f" at {d.location}" if d.location else "")
            for d in analysis.damage_descriptions
        ]
        parts.append("Visible Damage:")
        parts.extend(damage_texts)

    if analysis.visible_parts:
        worn_parts = [p for p in analysis.visible_parts if p.condition in ("worn", "damaged")]
        if worn_parts:
            parts.append("\nWorn/Damaged Parts:")
            for p in worn_parts:
                note = f" - {p.notes}" if p.notes else ""
                parts.append(f"- {p.part_name}: {p.condition}{note}")

    if analysis.safety_concerns:
        parts.append("\nSafety Concerns:")
        for concern in analysis.safety_concerns:
            parts.append(f"- {concern}")

    if analysis.recommended_checks:
        parts.append("\nRecommended Checks:")
        for check in analysis.recommended_checks:
            parts.append(f"- {check}")

    if analysis.overall_condition != "unknown":
        parts.append(f"\nOverall Visual Condition: {analysis.overall_condition}")

    return "\n".join(parts)


# Singleton instance
_vlm_service: Optional[VLMService] = None


def get_vlm_service(db: Optional[Session] = None) -> VLMService:
    """Get or create the VLM service."""
    global _vlm_service
    if _vlm_service is None or db is not None:
        _vlm_service = VLMService(db=db)
    return _vlm_service
