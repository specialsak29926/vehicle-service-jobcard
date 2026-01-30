"""
Qwen LLM Service for AI-powered vehicle diagnosis.
Uses Qwen 2.5 on RunPod for:
1. Problem extraction from text/transcript
2. Root cause analysis
3. Solution recommendations
4. Parts and labor estimation
"""

import json
import time
import re
from dataclasses import dataclass, field
from typing import Optional, List
from uuid import UUID
from decimal import Decimal

import httpx
import structlog
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.ai_diagnosis import AIDiagnosisLog


# =============================================================================
# Data Classes (shared with other services)
# =============================================================================

@dataclass
class ExtractedProblem:
    """Extracted problem from user input."""

    raw_text: str
    normalized_text: str
    category_code: Optional[str] = None
    category_name: Optional[str] = None
    standard_issue_id: Optional[str] = None
    confidence: float = 0.0
    is_custom: bool = False
    severity_hint: Optional[str] = None


@dataclass
class SuggestedPart:
    """Suggested part for repair."""

    part_name: str
    quantity: int = 1
    estimated_unit_price: Decimal = Decimal("0")
    part_number: Optional[str] = None
    notes: Optional[str] = None


@dataclass
class IssueDiagnosis:
    """Diagnosis for a single issue."""

    problem_index: int
    problem_summary: str
    root_cause: str
    recommended_solution: str
    severity: str
    urgency_notes: Optional[str] = None
    estimated_labor_hours: Decimal = Decimal("0")
    diagnosis_confidence: float = 0.0
    suggested_parts: List[SuggestedPart] = field(default_factory=list)


@dataclass
class FullDiagnosis:
    """Complete diagnosis result."""

    diagnoses: List[IssueDiagnosis]
    priority_level: str
    executive_summary: str
    total_estimated_labor_hours: Decimal
    total_estimated_parts_cost: Decimal


# =============================================================================
# Utility Functions
# =============================================================================

def format_categories_for_prompt(categories: list) -> str:
    """Format categories and issues for LLM prompt context."""
    lines = []
    for category in categories:
        lines.append(f"\n## {category['name']} ({category['code']})")
        if category.get('issues'):
            for issue in category['issues']:
                keywords = ", ".join(issue.get('keywords', []))
                lines.append(
                    f"  - {issue['code']}: {issue['name']}"
                    f" [Keywords: {keywords}]"
                )
    return "\n".join(lines)


def format_problems_for_diagnosis(problems: list) -> str:
    """Format extracted problems for diagnosis prompt."""
    return json.dumps(problems, indent=2, ensure_ascii=False)

settings = get_settings()
logger = structlog.get_logger()


# Qwen 2.5 optimized prompts with chat template
QWEN_PROBLEM_EXTRACTION_SYSTEM = """You are an automotive service expert. Extract vehicle problems from customer complaints.
You MUST output ONLY valid JSON array, no explanation or additional text.
Each problem should have: raw_text, normalized_text, category_code, category_name, confidence (0-1), severity_hint (critical/high/medium/low)."""

QWEN_PROBLEM_EXTRACTION_USER = """Vehicle: {vehicle_make} {vehicle_model} ({vehicle_year})
Registration: {vehicle_registration}
Mileage: {vehicle_mileage} km

Available categories:
{categories_json}

Customer complaint ({input_type}):
{input_text}

Extract all problems as JSON array:
[{{"raw_text": "original text from complaint", "normalized_text": "standardized description", "category_code": "code", "category_name": "category", "confidence": 0.9, "severity_hint": "medium"}}]"""

QWEN_DIAGNOSIS_SYSTEM = """You are an expert automotive mechanic. Analyze vehicle problems and provide diagnosis.
You MUST output ONLY valid JSON with this structure:
{
  "diagnoses": [
    {
      "problem_index": 0,
      "problem_summary": "brief summary",
      "root_cause": "root cause analysis",
      "recommended_solution": "repair steps",
      "severity": "critical/high/medium/low",
      "urgency_notes": "urgency info or null",
      "estimated_labor_hours": 1.5,
      "diagnosis_confidence": 0.85,
      "suggested_parts": [
        {"part_name": "name", "quantity": 1, "estimated_unit_price": 500, "part_number": "optional", "notes": "optional"}
      ]
    }
  ],
  "overall_assessment": {
    "priority_level": "high/medium/low",
    "executive_summary": "overall summary",
    "total_estimated_labor_hours": 2.5,
    "total_estimated_parts_cost": 1500
  }
}"""

QWEN_DIAGNOSIS_USER = """Vehicle: {vehicle_make} {vehicle_model} ({vehicle_year})
Mileage: {vehicle_mileage} km

Problems to diagnose:
{extracted_problems_json}

Provide detailed diagnosis with root cause, solution, and parts estimate in INR.
Output JSON only:"""


class QwenLLMService:
    """Service for Qwen 2.5 on RunPod interactions."""

    def __init__(self, db: Optional[Session] = None):
        self.settings = get_settings()
        self.db = db
        self.endpoint_url = self.settings.RUNPOD_LLM_ENDPOINT_URL
        self.api_key = self.settings.RUNPOD_API_KEY
        self.model_name = self.settings.RUNPOD_LLM_MODEL_NAME
        self.max_tokens = self.settings.RUNPOD_LLM_MAX_TOKENS
        self.temperature = self.settings.RUNPOD_LLM_TEMPERATURE
        self.timeout = self.settings.RUNPOD_LLM_TIMEOUT_SECONDS

    def extract_problems(
        self,
        input_text: str,
        categories: list,
        vehicle_info: dict,
        job_card_id: UUID,
        input_type: str = "text",
    ) -> List[ExtractedProblem]:
        """Extract vehicle problems from user input using Qwen 2.5."""

        categories_context = format_categories_for_prompt(categories)

        user_message = QWEN_PROBLEM_EXTRACTION_USER.format(
            input_text=input_text,
            categories_json=categories_context,
            vehicle_registration=vehicle_info.get("registration", "Unknown"),
            vehicle_make=vehicle_info.get("make", "Unknown"),
            vehicle_model=vehicle_info.get("model", "Unknown"),
            vehicle_year=vehicle_info.get("year", "Unknown"),
            vehicle_mileage=vehicle_info.get("mileage", "Unknown"),
            input_type=input_type,
        )

        response = self._call_qwen(
            system_message=QWEN_PROBLEM_EXTRACTION_SYSTEM,
            user_message=user_message,
            job_card_id=job_card_id,
            template_name="problem_extraction",
        )

        return self._parse_problems(response)

    def generate_diagnosis(
        self,
        problems: List[ExtractedProblem],
        vehicle_info: dict,
        job_card_id: UUID,
    ) -> FullDiagnosis:
        """Generate full diagnosis with root cause, solution, and estimates using Qwen 2.5."""

        problems_data = [
            {
                "index": i,
                "raw_text": p.raw_text,
                "normalized_text": p.normalized_text,
                "category_name": p.category_name,
                "severity_hint": p.severity_hint,
            }
            for i, p in enumerate(problems)
        ]

        user_message = QWEN_DIAGNOSIS_USER.format(
            extracted_problems_json=format_problems_for_diagnosis(problems_data),
            vehicle_make=vehicle_info.get("make", "Unknown"),
            vehicle_model=vehicle_info.get("model", "Unknown"),
            vehicle_year=vehicle_info.get("year", "Unknown"),
            vehicle_mileage=vehicle_info.get("mileage", "Unknown"),
        )

        response = self._call_qwen(
            system_message=QWEN_DIAGNOSIS_SYSTEM,
            user_message=user_message,
            job_card_id=job_card_id,
            template_name="full_diagnosis",
        )

        return self._parse_diagnosis(response)

    def _call_qwen(
        self,
        system_message: str,
        user_message: str,
        job_card_id: UUID,
        template_name: str,
    ) -> str:
        """Call Qwen via RunPod with logging."""

        start_time = time.time()
        error_msg = None
        success = True
        response_text = ""
        tokens_input = 0
        tokens_output = 0

        # Build prompt for logging
        full_prompt = f"System: {system_message}\n\nUser: {user_message}"

        try:
            # Determine endpoint type and call accordingly
            if "/runsync" in self.endpoint_url or "/run" in self.endpoint_url:
                response_text = self._call_runpod_serverless(system_message, user_message)
            else:
                response_text, tokens_input, tokens_output = self._call_vllm_endpoint(
                    system_message, user_message
                )

            logger.info(
                "Qwen API call successful",
                template=template_name,
                model=self.model_name,
                response_length=len(response_text),
            )

        except Exception as e:
            error_msg = str(e)
            success = False
            logger.error("Qwen API call failed", error=error_msg, template=template_name)
            raise

        finally:
            latency_ms = int((time.time() - start_time) * 1000)

            # Log to database
            if self.db:
                log = AIDiagnosisLog(
                    job_card_id=job_card_id,
                    prompt_template=template_name,
                    prompt_text=full_prompt,
                    response_text=response_text or "",
                    model_used=f"qwen:{self.model_name}",
                    tokens_input=tokens_input,
                    tokens_output=tokens_output,
                    latency_ms=latency_ms,
                    success=success,
                    error_message=error_msg,
                )
                self.db.add(log)
                self.db.commit()

        return response_text

    def _call_runpod_serverless(self, system_message: str, user_message: str) -> str:
        """Call RunPod Serverless endpoint."""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # Build request for vLLM serverless
        body = {
            "input": {
                "messages": [
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message},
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
                        # vLLM format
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
                            if "message" in first:
                                return first["message"].get("content", "").strip()

                # Check for async status
                if result.get("status") == "IN_QUEUE":
                    return self._poll_runpod_result(result.get("id"))

                logger.warning("Unexpected RunPod response format", response=result)
                return ""

        except httpx.HTTPError as e:
            logger.error("RunPod API call failed", error=str(e))
            raise QwenLLMError(f"RunPod API call failed: {e}")

    def _call_vllm_endpoint(
        self, system_message: str, user_message: str
    ) -> tuple[str, int, int]:
        """Call vLLM server directly (OpenAI-compatible API)."""

        headers = {
            "Content-Type": "application/json",
        }

        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        # OpenAI-compatible chat completion format
        body = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message},
            ],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }

        try:
            # vLLM exposes /v1/chat/completions
            endpoint = self.endpoint_url
            if not endpoint.endswith("/v1/chat/completions"):
                endpoint = endpoint.rstrip("/") + "/v1/chat/completions"

            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    endpoint,
                    headers=headers,
                    json=body,
                )
                response.raise_for_status()
                result = response.json()

                # Extract token usage
                usage = result.get("usage", {})
                tokens_input = usage.get("prompt_tokens", 0)
                tokens_output = usage.get("completion_tokens", 0)

                # OpenAI format response
                if "choices" in result and len(result["choices"]) > 0:
                    message = result["choices"][0].get("message", {})
                    content = message.get("content", "").strip()
                    return content, tokens_input, tokens_output

                logger.warning("Unexpected vLLM response format", response=result)
                return "", 0, 0

        except httpx.HTTPError as e:
            logger.error("vLLM API call failed", error=str(e))
            raise QwenLLMError(f"vLLM API call failed: {e}")

    def _poll_runpod_result(self, job_id: str, max_wait: int = 120) -> str:
        """Poll RunPod async job for result."""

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
                        elif isinstance(output, dict):
                            if "text" in output:
                                return output["text"].strip()
                            if "choices" in output:
                                choices = output["choices"]
                                if choices and len(choices) > 0:
                                    message = choices[0].get("message", {})
                                    return message.get("content", "").strip()
                        return str(output)
                    elif status in ("FAILED", "CANCELLED"):
                        raise QwenLLMError(f"RunPod job {status}: {result.get('error')}")

                    time.sleep(2)

            except httpx.HTTPError as e:
                logger.warning("Poll request failed, retrying", error=str(e))
                time.sleep(2)

        raise QwenLLMError(f"RunPod job timed out after {max_wait}s")

    def _parse_problems(self, response: str) -> List[ExtractedProblem]:
        """Parse Qwen response into ExtractedProblem objects."""
        try:
            json_str = self._extract_json(response)
            data = json.loads(json_str)

            problems = []
            for item in data:
                problems.append(
                    ExtractedProblem(
                        raw_text=item.get("raw_text", ""),
                        normalized_text=item.get("normalized_text", ""),
                        category_code=item.get("category_code"),
                        category_name=item.get("category_name"),
                        standard_issue_id=item.get("standard_issue_id"),
                        confidence=float(item.get("confidence", 0)),
                        is_custom=bool(item.get("is_custom", False)),
                        severity_hint=item.get("severity_hint"),
                    )
                )
            return problems

        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.error("Failed to parse problems response", error=str(e), response=response[:500])
            return []

    def _parse_diagnosis(self, response: str) -> FullDiagnosis:
        """Parse Qwen response into FullDiagnosis object."""
        try:
            json_str = self._extract_json(response)
            data = json.loads(json_str)

            diagnoses = []
            for item in data.get("diagnoses", []):
                parts = []
                for part in item.get("suggested_parts", []):
                    parts.append(
                        SuggestedPart(
                            part_name=part.get("part_name", ""),
                            quantity=int(part.get("quantity", 1)),
                            estimated_unit_price=Decimal(
                                str(part.get("estimated_unit_price", 0))
                            ),
                            part_number=part.get("part_number"),
                            notes=part.get("notes"),
                        )
                    )

                diagnoses.append(
                    IssueDiagnosis(
                        problem_index=int(item.get("problem_index", 0)),
                        problem_summary=item.get("problem_summary", ""),
                        root_cause=item.get("root_cause", ""),
                        recommended_solution=item.get("recommended_solution", ""),
                        severity=item.get("severity", "medium"),
                        urgency_notes=item.get("urgency_notes"),
                        estimated_labor_hours=Decimal(
                            str(item.get("estimated_labor_hours", 0))
                        ),
                        diagnosis_confidence=float(
                            item.get("diagnosis_confidence", 0)
                        ),
                        suggested_parts=parts,
                    )
                )

            overall = data.get("overall_assessment", {})
            return FullDiagnosis(
                diagnoses=diagnoses,
                priority_level=overall.get("priority_level", "medium"),
                executive_summary=overall.get("executive_summary", ""),
                total_estimated_labor_hours=Decimal(
                    str(overall.get("total_estimated_labor_hours", 0))
                ),
                total_estimated_parts_cost=Decimal(
                    str(overall.get("total_estimated_parts_cost", 0))
                ),
            )

        except (json.JSONDecodeError, KeyError, TypeError) as e:
            logger.error("Failed to parse diagnosis response", error=str(e), response=response[:500])
            return FullDiagnosis(
                diagnoses=[],
                priority_level="medium",
                executive_summary="Unable to generate diagnosis",
                total_estimated_labor_hours=Decimal("0"),
                total_estimated_parts_cost=Decimal("0"),
            )

    def _extract_json(self, text: str) -> str:
        """Extract JSON from text, handling markdown code blocks."""
        # Try to find JSON in code blocks
        code_block_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if code_block_match:
            return code_block_match.group(1).strip()

        # Try to find raw JSON (array or object)
        json_match = re.search(r"(\[[\s\S]*\]|\{[\s\S]*\})", text)
        if json_match:
            return json_match.group(1).strip()

        return text.strip()


    async def chat_completion_async(
        self,
        messages: List[dict],
        max_tokens: int = 500,
        temperature: float = 0.1,
    ) -> dict:
        """
        Async chat completion call for LLM-powered analysis.

        This is used by AI selection service and diagnosis endpoints
        for free-form LLM queries.

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Max tokens for response
            temperature: Sampling temperature

        Returns:
            Dict with 'content' key containing the response text
        """
        import asyncio

        # Extract system and user messages
        system_msg = ""
        user_msg = ""
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            elif msg["role"] == "user":
                user_msg = msg["content"]

        # If only user message provided, use it directly
        if not system_msg and user_msg:
            system_msg = "You are an expert automotive service assistant. Respond accurately and concisely."
        if not user_msg:
            user_msg = system_msg
            system_msg = "You are an expert automotive service assistant."

        # Save original settings and override for this call
        orig_max_tokens = self.max_tokens
        orig_temperature = self.temperature
        self.max_tokens = max_tokens
        self.temperature = temperature

        try:
            # Run synchronous call in executor to make it async
            loop = asyncio.get_event_loop()
            response_text = await loop.run_in_executor(
                None,
                self._call_llm_raw,
                system_msg,
                user_msg,
            )

            return {"content": response_text}

        finally:
            # Restore original settings
            self.max_tokens = orig_max_tokens
            self.temperature = orig_temperature

    def _call_llm_raw(self, system_message: str, user_message: str) -> str:
        """
        Raw LLM call without job card logging.

        Used for general-purpose LLM queries where we don't have a job card context.
        """
        try:
            # Determine endpoint type and call accordingly
            if "/runsync" in self.endpoint_url or "/run" in self.endpoint_url:
                return self._call_runpod_serverless(system_message, user_message)
            else:
                response_text, _, _ = self._call_vllm_endpoint(system_message, user_message)
                return response_text

        except Exception as e:
            logger.error("Raw LLM call failed", error=str(e))
            raise


class QwenLLMError(Exception):
    """Exception raised for Qwen LLM errors."""
    pass
