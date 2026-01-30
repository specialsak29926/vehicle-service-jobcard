"""
AI Selection Service for Structured Job Cards.

Analyzes raw customer voice transcripts (Hinglish) and auto-selects
predefined maintenance/repair checkboxes for the dealer-level job card.

This service:
1. Matches keywords from voice transcript to repair/maintenance options
2. Uses LLM for complex Hinglish understanding when keywords don't match
3. Suggests service type based on vehicle history
4. Returns structured selections for the dealer to review
"""

import logging
import re
import time
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.models.service_options import (
    MaintenanceOption,
    RepairOption,
    ServiceTypeRule,
    StructuredServiceType,
)
from app.models.job_card import JobCard, JobCardStatus
from app.services.llm_factory import get_llm_service

logger = logging.getLogger(__name__)


@dataclass
class AISelectionResult:
    """Result of AI analysis and selection."""

    # Selected maintenance options (list of option IDs)
    maintenance_selections: List[str] = field(default_factory=list)
    other_maintenance_specify: Optional[str] = None

    # Selected repair options (list of option IDs)
    repair_selections: List[str] = field(default_factory=list)
    other_repair_specify: Optional[str] = None

    # Suggested service type
    suggested_service_type: Optional[str] = None
    service_type_reason: Optional[str] = None

    # Confidence and metadata
    overall_confidence: float = 0.0
    matched_keywords: Dict[str, List[str]] = field(default_factory=dict)
    confidence_scores: Dict[str, float] = field(default_factory=dict)
    processing_time_ms: int = 0
    used_llm: bool = False
    llm_response: Optional[str] = None


@dataclass
class ServiceTypeSuggestion:
    """Suggestion for service type based on history."""

    service_type: str
    confidence: str  # "high", "medium", "low"
    reason: str
    service_count: int


class AISelectionService:
    """
    AI service for analyzing customer complaints and selecting structured options.

    Uses a hybrid approach:
    1. Keyword matching (fast, high precision)
    2. LLM analysis for complex Hinglish (when keywords insufficient)
    """

    # Confidence thresholds
    KEYWORD_CONFIDENCE = 0.85
    LLM_CONFIDENCE = 0.75
    FALLBACK_CONFIDENCE = 0.40

    # Minimum keywords needed for high confidence match
    MIN_KEYWORDS_FOR_MATCH = 1

    def __init__(self, db: AsyncSession):
        """Initialize the AI selection service."""
        self.db = db
        self._maintenance_cache: Optional[List[MaintenanceOption]] = None
        self._repair_cache: Optional[List[RepairOption]] = None

    async def _load_options(self, tenant_id: Optional[UUID] = None) -> None:
        """Load maintenance and repair options from database."""
        # Load maintenance options
        result = await self.db.execute(
            select(MaintenanceOption)
            .where(MaintenanceOption.is_active == True)
            .where(
                or_(
                    MaintenanceOption.tenant_id == None,
                    MaintenanceOption.tenant_id == tenant_id,
                )
            )
            .order_by(MaintenanceOption.display_order)
        )
        self._maintenance_cache = list(result.scalars().all())

        # Load repair options
        result = await self.db.execute(
            select(RepairOption)
            .where(RepairOption.is_active == True)
            .where(
                or_(
                    RepairOption.tenant_id == None,
                    RepairOption.tenant_id == tenant_id,
                )
            )
            .order_by(RepairOption.display_order)
        )
        self._repair_cache = list(result.scalars().all())

    def _keyword_match(
        self,
        text: str,
        keywords: List[str],
    ) -> Tuple[bool, List[str]]:
        """
        Check if any keywords match in the text.

        Returns:
            Tuple of (matched: bool, matched_keywords: List[str])
        """
        text_lower = text.lower()
        matched = []

        for keyword in keywords or []:
            keyword_lower = keyword.lower()
            # Use word boundary matching for better accuracy
            if re.search(rf'\b{re.escape(keyword_lower)}\b', text_lower):
                matched.append(keyword)
            # Also check for partial match (for compound words)
            elif keyword_lower in text_lower:
                matched.append(keyword)

        return len(matched) >= self.MIN_KEYWORDS_FOR_MATCH, matched

    async def analyze_and_select(
        self,
        raw_transcript: str,
        tenant_id: Optional[UUID] = None,
        use_llm_fallback: bool = True,
    ) -> AISelectionResult:
        """
        Analyze raw customer transcript and auto-select checkboxes.

        Args:
            raw_transcript: The exact voice transcription (Hinglish)
            tenant_id: Optional tenant ID for tenant-specific options
            use_llm_fallback: Whether to use LLM for unmatched text

        Returns:
            AISelectionResult with selected options and metadata
        """
        start_time = time.time()
        result = AISelectionResult()

        if not raw_transcript or not raw_transcript.strip():
            logger.warning("Empty transcript provided for AI selection")
            return result

        # Load options if not cached
        if self._maintenance_cache is None or self._repair_cache is None:
            await self._load_options(tenant_id)

        # Normalize transcript for matching
        transcript_normalized = raw_transcript.strip()

        # ─────────────────────────────────────────────────────────────────────
        # STEP 1: Keyword-based matching for maintenance options
        # ─────────────────────────────────────────────────────────────────────
        for option in self._maintenance_cache or []:
            if option.id == "other_maintenance":
                continue  # Handle "other" separately

            matched, matched_keywords = self._keyword_match(
                transcript_normalized,
                option.keywords or [],
            )

            if matched:
                result.maintenance_selections.append(option.id)
                result.matched_keywords[option.id] = matched_keywords
                result.confidence_scores[option.id] = self.KEYWORD_CONFIDENCE
                logger.debug(f"Maintenance matched: {option.id} via keywords {matched_keywords}")

        # ─────────────────────────────────────────────────────────────────────
        # STEP 2: Keyword-based matching for repair options
        # ─────────────────────────────────────────────────────────────────────
        for option in self._repair_cache or []:
            if option.id == "other_repair":
                continue  # Handle "other" separately

            matched, matched_keywords = self._keyword_match(
                transcript_normalized,
                option.keywords or [],
            )

            if matched:
                result.repair_selections.append(option.id)
                result.matched_keywords[option.id] = matched_keywords
                result.confidence_scores[option.id] = self.KEYWORD_CONFIDENCE
                logger.debug(f"Repair matched: {option.id} via keywords {matched_keywords}")

        # ─────────────────────────────────────────────────────────────────────
        # STEP 3: LLM for complex Hinglish or to catch missed categories
        # ─────────────────────────────────────────────────────────────────────
        # Use LLM if no matches found OR to catch additional issues the keywords missed
        if use_llm_fallback:
            try:
                llm_result = await self._analyze_with_llm(transcript_normalized)
                if llm_result:
                    result.used_llm = True
                    result.llm_response = str(llm_result)

                    # Merge LLM suggestions with lower confidence
                    for selection in llm_result.get("maintenance_selections", []):
                        if selection not in result.maintenance_selections:
                            # Validate against available options
                            if any(opt.id == selection for opt in self._maintenance_cache or []):
                                result.maintenance_selections.append(selection)
                                result.confidence_scores[selection] = self.LLM_CONFIDENCE

                    for selection in llm_result.get("repair_selections", []):
                        if selection not in result.repair_selections:
                            # Validate against available options
                            if any(opt.id == selection for opt in self._repair_cache or []):
                                result.repair_selections.append(selection)
                                result.confidence_scores[selection] = self.LLM_CONFIDENCE

                    # Handle "other" specify from LLM
                    if llm_result.get("other_maintenance_specify"):
                        result.maintenance_selections.append("other_maintenance")
                        result.other_maintenance_specify = llm_result["other_maintenance_specify"]

                    if llm_result.get("other_repair_specify"):
                        result.repair_selections.append("other_repair")
                        result.other_repair_specify = llm_result["other_repair_specify"]

            except Exception as e:
                logger.error(f"LLM analysis failed: {e}")

        # ─────────────────────────────────────────────────────────────────────
        # STEP 4: Fallback to "Other Repair" if nothing matched
        # ─────────────────────────────────────────────────────────────────────
        if not result.maintenance_selections and not result.repair_selections:
            result.repair_selections.append("other_repair")
            result.other_repair_specify = transcript_normalized[:500]  # First 500 chars
            result.confidence_scores["other_repair"] = self.FALLBACK_CONFIDENCE
            logger.info(f"No matches found, falling back to other_repair")

        # Calculate overall confidence
        if result.confidence_scores:
            result.overall_confidence = sum(result.confidence_scores.values()) / len(result.confidence_scores)

        # Calculate processing time
        result.processing_time_ms = int((time.time() - start_time) * 1000)

        logger.info(
            f"AI Selection complete: {len(result.maintenance_selections)} maintenance, "
            f"{len(result.repair_selections)} repairs, confidence={result.overall_confidence:.2f}, "
            f"time={result.processing_time_ms}ms"
        )

        return result

    async def _analyze_with_llm(self, transcript: str) -> Optional[Dict[str, Any]]:
        """
        Use LLM to analyze transcript and extract selections.

        The LLM understands Hinglish and maps to our predefined options.
        """
        try:
            llm_service = get_llm_service()

            # Build prompt with available options
            maintenance_options_str = ", ".join(
                f'"{opt.id}": {opt.name}' for opt in self._maintenance_cache or []
            )
            repair_options_str = ", ".join(
                f'"{opt.id}": {opt.name}' for opt in self._repair_cache or []
            )

            prompt = f"""Analyze this customer vehicle complaint (may be in Hindi, Hinglish, or English) and identify which service options apply.

Customer said: "{transcript}"

Available MAINTENANCE options: {{{maintenance_options_str}}}
Available REPAIR options: {{{repair_options_str}}}

Instructions:
1. Identify ALL maintenance items that apply based on the complaint
2. Identify ALL repair items that apply based on the complaint
3. IMPORTANT: If ANY part of the customer's complaint does not clearly fit into one of the predefined options above, you MUST use "other_maintenance" or "other_repair" and describe the issue in the specify text. Do NOT ignore or drop any part of the complaint.
4. If the complaint mentions multiple problems, select ALL relevant categories. For any problem that doesn't match a predefined category, add it to the "other" specify text.
5. The specify text should be a clear, concise description in English of what the customer described.

Return a JSON object with:
{{
  "maintenance_selections": ["option_id1", ...],
  "repair_selections": ["option_id1", ...],
  "other_maintenance_specify": null or "description of maintenance issues not covered above",
  "other_repair_specify": null or "description of repair issues not covered above"
}}

Only return the JSON object, nothing else."""

            # Call LLM
            response = await llm_service.chat_completion_async(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.1,  # Low temperature for consistent results
            )

            # Parse JSON response
            import json
            response_text = response.get("content", "").strip()

            # Try to extract JSON from response
            if response_text.startswith("{"):
                return json.loads(response_text)
            else:
                # Try to find JSON in response
                json_match = re.search(r'\{[^{}]*\}', response_text)
                if json_match:
                    return json.loads(json_match.group())

            return None

        except Exception as e:
            logger.error(f"LLM analysis error: {e}")
            return None

    async def suggest_service_type(
        self,
        vehicle_id: UUID,
        tenant_id: Optional[UUID] = None,
    ) -> ServiceTypeSuggestion:
        """
        Suggest service type based on vehicle service history.

        Uses ServiceTypeRule to determine:
        - Free Service 1/2/3 for new vehicles
        - Paid Service for vehicles with 3+ services
        - Other Repairs based on complaint content

        Args:
            vehicle_id: The vehicle UUID
            tenant_id: Optional tenant ID for tenant-specific rules

        Returns:
            ServiceTypeSuggestion with type, confidence, and reason
        """
        # Count completed services for this vehicle
        result = await self.db.execute(
            select(JobCard)
            .where(JobCard.vehicle_id == vehicle_id)
            .where(JobCard.status == JobCardStatus.COMPLETED)
        )
        completed_jobs = result.scalars().all()
        service_count = len(completed_jobs)

        # Get applicable service type rule
        result = await self.db.execute(
            select(ServiceTypeRule)
            .where(ServiceTypeRule.is_active == True)
            .where(
                or_(
                    ServiceTypeRule.tenant_id == None,
                    ServiceTypeRule.tenant_id == tenant_id,
                )
            )
            .where(ServiceTypeRule.service_count_min <= service_count)
            .where(
                or_(
                    ServiceTypeRule.service_count_max == None,
                    ServiceTypeRule.service_count_max >= service_count,
                )
            )
            .order_by(ServiceTypeRule.priority.desc())
        )
        rule = result.scalar_one_or_none()

        if rule:
            service_type = rule.suggested_service_type
            confidence = "high"

            # Generate human-readable reason
            if service_type == StructuredServiceType.FREE_SERVICE_1.value:
                reason = "This is the vehicle's first service (Free Service 1)"
            elif service_type == StructuredServiceType.FREE_SERVICE_2.value:
                reason = f"Vehicle has had 1 previous service (Free Service 2)"
            elif service_type == StructuredServiceType.FREE_SERVICE_3.value:
                reason = f"Vehicle has had 2 previous services (Free Service 3)"
            elif service_type == StructuredServiceType.PAID_SERVICE.value:
                reason = f"Vehicle has had {service_count} previous services (Paid Service)"
            else:
                reason = f"Based on {service_count} previous service(s)"

            return ServiceTypeSuggestion(
                service_type=service_type,
                confidence=confidence,
                reason=reason,
                service_count=service_count,
            )
        else:
            # Default to paid service if no rule matches
            return ServiceTypeSuggestion(
                service_type=StructuredServiceType.PAID_SERVICE.value,
                confidence="low",
                reason="No matching rule found, defaulting to paid service",
                service_count=service_count,
            )

    async def analyze_complete(
        self,
        raw_transcript: str,
        vehicle_id: UUID,
        tenant_id: Optional[UUID] = None,
    ) -> AISelectionResult:
        """
        Complete analysis including service type suggestion.

        Combines:
        1. Checkbox selection from transcript
        2. Service type suggestion from history

        Args:
            raw_transcript: The customer's complaint
            vehicle_id: The vehicle UUID
            tenant_id: Optional tenant ID

        Returns:
            AISelectionResult with all selections and service type
        """
        # Get checkbox selections
        result = await self.analyze_and_select(
            raw_transcript=raw_transcript,
            tenant_id=tenant_id,
            use_llm_fallback=True,
        )

        # Get service type suggestion
        service_suggestion = await self.suggest_service_type(
            vehicle_id=vehicle_id,
            tenant_id=tenant_id,
        )

        result.suggested_service_type = service_suggestion.service_type
        result.service_type_reason = service_suggestion.reason

        return result

    async def _call_llm_for_diagnosis(self, prompt: str) -> Optional[Dict[str, Any]]:
        """
        Call LLM for technician diagnosis assistance.

        Args:
            prompt: The diagnosis prompt with all context

        Returns:
            Dictionary with diagnosis results or None if failed
        """
        try:
            llm_service = get_llm_service()

            response = await llm_service.chat_completion_async(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=800,
                temperature=0.3,  # Slightly higher for more creative suggestions
            )

            # Parse JSON response
            import json
            response_text = response.get("content", "").strip()

            # Try to extract JSON from response
            if response_text.startswith("{"):
                return json.loads(response_text)
            else:
                # Try to find JSON in response
                json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())

            # If no JSON found, try to parse structured text
            return self._parse_diagnosis_text(response_text)

        except Exception as e:
            logger.error(f"LLM diagnosis error: {e}")
            return None

    def _parse_diagnosis_text(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Parse unstructured LLM response into diagnosis format.

        Fallback when LLM doesn't return proper JSON.
        """
        try:
            result = {
                "possible_causes": [],
                "recommended_actions": [],
                "suggested_parts": [],
                "estimated_labor_hours": 1.0,
                "severity": "medium",
                "confidence": 0.6
            }

            lines = text.split('\n')
            current_section = None

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                lower_line = line.lower()

                # Detect section headers
                if "cause" in lower_line or "root" in lower_line:
                    current_section = "causes"
                elif "action" in lower_line or "recommend" in lower_line:
                    current_section = "actions"
                elif "part" in lower_line:
                    current_section = "parts"
                elif line.startswith("-") or line.startswith("*") or line[0].isdigit():
                    # This is a list item
                    item = line.lstrip("-*0123456789. ")
                    if current_section == "causes":
                        result["possible_causes"].append(item)
                    elif current_section == "actions":
                        result["recommended_actions"].append(item)
                    elif current_section == "parts":
                        result["suggested_parts"].append(item)

            return result if result["possible_causes"] else None

        except Exception:
            return None
