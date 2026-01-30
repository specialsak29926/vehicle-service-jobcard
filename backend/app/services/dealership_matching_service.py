"""
Dealership Matching Service.

Deterministic regex-based matching of extracted problems to dealership subcategories.
Supports priority-based matching: regex > LLM hint > keyword > fallback.
"""

import re
import logging
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.dealership_template import (
    ServiceType,
    SubcategoryCode,
    FreeServiceEligibility,
    ServiceSubcategory,
    SubcategoryChecklistItem,
    VehicleServiceHistory,
)
from app.db.dealership_patterns import SUBCATEGORY_CONFIG, get_all_patterns

logger = logging.getLogger(__name__)


@dataclass
class MatchResult:
    """Result of matching an extracted problem to a checklist item."""

    subcategory_code: SubcategoryCode
    subcategory_id: Optional[UUID]
    subcategory_name: str
    item_code: str
    item_id: Optional[UUID]
    item_name: str
    match_method: str  # 'regex', 'llm', 'keyword', 'fallback'
    match_confidence: float
    matched_pattern: Optional[str]
    matched_text: str
    requires_specify: bool = False
    specify_text: Optional[str] = None


@dataclass
class ServiceEligibility:
    """Service eligibility determination result."""

    service_type: ServiceType
    is_free_service: bool
    free_service_reason: Optional[FreeServiceEligibility]
    service_number: int


class DealershipMatchingService:
    """
    Service for matching extracted problems to dealership subcategories.

    Uses priority-based matching:
    1. Regex patterns (confidence 0.95)
    2. LLM category hints (confidence 0.80)
    3. Keyword matching (confidence 0.60)
    4. Fallback to OTHER_REPAIRS (confidence 0.40)
    """

    # Confidence levels for different match methods
    REGEX_CONFIDENCE = 0.95
    LLM_CONFIDENCE = 0.80
    KEYWORD_CONFIDENCE = 0.60
    FALLBACK_CONFIDENCE = 0.40

    # Number of free services
    FREE_SERVICE_COUNT = 3

    def __init__(self, db: Optional[AsyncSession] = None):
        """
        Initialize the matching service.

        Args:
            db: Optional async database session for loading patterns from DB
        """
        self.db = db
        self._patterns_cache: Optional[List[Dict[str, Any]]] = None
        self._subcategory_cache: Dict[str, Any] = {}

    def _get_patterns(self) -> List[Dict[str, Any]]:
        """Get all patterns for matching (cached)."""
        if self._patterns_cache is None:
            self._patterns_cache = get_all_patterns()
        return self._patterns_cache

    def _get_subcategory_config(self, code: SubcategoryCode) -> Dict[str, Any]:
        """Get subcategory configuration by code (cached)."""
        if code not in self._subcategory_cache:
            self._subcategory_cache[code] = SUBCATEGORY_CONFIG.get(code, {})
        return self._subcategory_cache[code]

    def match_problem(
        self,
        problem_text: str,
        llm_category_hint: Optional[str] = None,
    ) -> MatchResult:
        """
        Match a single problem to a subcategory/checklist item.

        Args:
            problem_text: The extracted problem text (normalized)
            llm_category_hint: Optional category hint from LLM extraction

        Returns:
            MatchResult with matched subcategory and item
        """
        problem_lower = problem_text.lower()

        # 1. Try regex matching (highest confidence)
        regex_match = self._match_by_regex(problem_text)
        if regex_match:
            return regex_match

        # 2. Try LLM category hint mapping (medium confidence)
        if llm_category_hint:
            llm_match = self._match_by_llm_hint(problem_text, llm_category_hint)
            if llm_match:
                return llm_match

        # 3. Try keyword matching (lower confidence)
        keyword_match = self._match_by_keyword(problem_text)
        if keyword_match:
            return keyword_match

        # 4. Fallback to OTHER_REPAIRS with specify text
        return self._create_fallback_match(problem_text)

    def _match_by_regex(self, problem_text: str) -> Optional[MatchResult]:
        """Match using regex patterns."""
        patterns = self._get_patterns()

        for pattern_info in patterns:
            pattern = pattern_info["pattern"]
            try:
                if re.search(pattern, problem_text, re.IGNORECASE | re.UNICODE):
                    subcat_code = pattern_info["subcategory_code"]
                    subcat_config = self._get_subcategory_config(subcat_code)

                    return MatchResult(
                        subcategory_code=subcat_code,
                        subcategory_id=None,  # Will be resolved from DB if needed
                        subcategory_name=subcat_config.get("name", str(subcat_code.value)),
                        item_code=pattern_info["item_code"],
                        item_id=None,
                        item_name=pattern_info["item_name"],
                        match_method="regex",
                        match_confidence=self.REGEX_CONFIDENCE,
                        matched_pattern=pattern,
                        matched_text=problem_text,
                    )
            except re.error as e:
                logger.warning(f"Invalid regex pattern '{pattern}': {e}")
                continue

        return None

    def _match_by_llm_hint(
        self, problem_text: str, category_hint: str
    ) -> Optional[MatchResult]:
        """Match using LLM-provided category hint."""
        hint_lower = category_hint.lower()

        # Map common LLM category names to subcategory codes
        category_mapping = {
            "brake": SubcategoryCode.BRAKES,
            "brakes": SubcategoryCode.BRAKES,
            "suspension": SubcategoryCode.SUSPENSION,
            "engine": SubcategoryCode.ENGINE_REPAIR,
            "transmission": SubcategoryCode.TRANSMISSION_REPAIR,
            "gearbox": SubcategoryCode.TRANSMISSION_REPAIR,
            "clutch": SubcategoryCode.TRANSMISSION_REPAIR,
            "battery": SubcategoryCode.BATTERY,
            "electrical": SubcategoryCode.OTHER_REPAIRS,
            "alignment": SubcategoryCode.WHEEL_ALIGNMENT,
            "wheel": SubcategoryCode.WHEEL_ALIGNMENT,
            "tire": SubcategoryCode.WHEEL_ALIGNMENT,
            "tyre": SubcategoryCode.WHEEL_ALIGNMENT,
            "ac": SubcategoryCode.OTHER_REPAIRS,
            "air conditioning": SubcategoryCode.OTHER_REPAIRS,
            "tune": SubcategoryCode.TUNE_UP,
            "service": SubcategoryCode.TUNE_UP,
            "oil": SubcategoryCode.TUNE_UP,
            "filter": SubcategoryCode.TUNE_UP,
        }

        matched_code = None
        for keyword, code in category_mapping.items():
            if keyword in hint_lower:
                matched_code = code
                break

        if matched_code:
            subcat_config = self._get_subcategory_config(matched_code)

            # Find first matching item or use first item
            items = subcat_config.get("items", [])
            if items:
                item = items[0]
                return MatchResult(
                    subcategory_code=matched_code,
                    subcategory_id=None,
                    subcategory_name=subcat_config.get("name", str(matched_code.value)),
                    item_code=item["code"],
                    item_id=None,
                    item_name=item["name"],
                    match_method="llm",
                    match_confidence=self.LLM_CONFIDENCE,
                    matched_pattern=None,
                    matched_text=problem_text,
                )

        return None

    def _match_by_keyword(self, problem_text: str) -> Optional[MatchResult]:
        """Match using keyword presence."""
        problem_lower = problem_text.lower()

        for subcat_code, subcat_config in SUBCATEGORY_CONFIG.items():
            for item in subcat_config.get("items", []):
                keywords = item.get("keywords", [])
                for keyword in keywords:
                    if keyword.lower() in problem_lower:
                        return MatchResult(
                            subcategory_code=subcat_code,
                            subcategory_id=None,
                            subcategory_name=subcat_config.get("name", str(subcat_code.value)),
                            item_code=item["code"],
                            item_id=None,
                            item_name=item["name"],
                            match_method="keyword",
                            match_confidence=self.KEYWORD_CONFIDENCE,
                            matched_pattern=None,
                            matched_text=problem_text,
                        )

        return None

    def _create_fallback_match(self, problem_text: str) -> MatchResult:
        """Create fallback match to OTHER_REPAIRS with specify text."""
        subcat_config = self._get_subcategory_config(SubcategoryCode.OTHER_REPAIRS)

        # Find the "Other - Specify" item
        specify_item = None
        for item in subcat_config.get("items", []):
            if item.get("requires_specify", False):
                specify_item = item
                break

        if not specify_item:
            # Use first item as fallback
            items = subcat_config.get("items", [])
            specify_item = items[-1] if items else {"code": "OTH-SPECIFY", "name": "Other - Specify"}

        return MatchResult(
            subcategory_code=SubcategoryCode.OTHER_REPAIRS,
            subcategory_id=None,
            subcategory_name=subcat_config.get("name", "Other Repairs"),
            item_code=specify_item["code"],
            item_id=None,
            item_name=specify_item["name"],
            match_method="fallback",
            match_confidence=self.FALLBACK_CONFIDENCE,
            matched_pattern=None,
            matched_text=problem_text,
            requires_specify=True,
            specify_text=problem_text,
        )

    def match_problems(
        self,
        problems: List[Dict[str, Any]],
    ) -> List[MatchResult]:
        """
        Match multiple extracted problems to subcategories.

        Args:
            problems: List of extracted problems (with 'description' and optional 'category_name')

        Returns:
            List of MatchResults
        """
        results = []

        for problem in problems:
            description = problem.get("description", problem.get("raw_text", ""))
            category_hint = problem.get("category_name")

            if not description:
                continue

            match_result = self.match_problem(description, category_hint)
            results.append(match_result)

        return results

    async def determine_service_eligibility(
        self,
        vehicle_id: UUID,
        subcategory_code: SubcategoryCode,
    ) -> ServiceEligibility:
        """
        Determine if service is free or paid based on vehicle history.

        Args:
            vehicle_id: Vehicle UUID
            subcategory_code: The subcategory of the service

        Returns:
            ServiceEligibility with service type and eligibility info
        """
        if not self.db:
            # Without DB, default to paid service
            return ServiceEligibility(
                service_type=ServiceType.PAID_SERVICE,
                is_free_service=False,
                free_service_reason=FreeServiceEligibility.NOT_ELIGIBLE,
                service_number=0,
            )

        # Get vehicle service history count
        result = await self.db.execute(
            select(VehicleServiceHistory)
            .where(VehicleServiceHistory.vehicle_id == vehicle_id)
            .order_by(VehicleServiceHistory.service_number.desc())
            .limit(1)
        )
        latest_history = result.scalar_one_or_none()

        service_count = latest_history.service_number if latest_history else 0
        next_service_number = service_count + 1

        # Determine eligibility
        subcat_config = self._get_subcategory_config(subcategory_code)
        default_service_type = ServiceType(
            subcat_config.get("default_service_type", "repair")
        )

        # First 3 services are free (except OTHER_REPAIRS)
        if service_count < self.FREE_SERVICE_COUNT:
            if subcategory_code != SubcategoryCode.OTHER_REPAIRS:
                reason_map = {
                    0: FreeServiceEligibility.FIRST_SERVICE,
                    1: FreeServiceEligibility.SECOND_SERVICE,
                    2: FreeServiceEligibility.THIRD_SERVICE,
                }
                return ServiceEligibility(
                    service_type=ServiceType.FREE_SERVICE,
                    is_free_service=True,
                    free_service_reason=reason_map.get(
                        service_count, FreeServiceEligibility.NOT_ELIGIBLE
                    ),
                    service_number=next_service_number,
                )

        # Default to paid service
        return ServiceEligibility(
            service_type=default_service_type,
            is_free_service=False,
            free_service_reason=FreeServiceEligibility.NOT_ELIGIBLE,
            service_number=next_service_number,
        )

    async def get_subcategory_by_code(
        self, code: SubcategoryCode
    ) -> Optional[ServiceSubcategory]:
        """Get subcategory from database by code."""
        if not self.db:
            return None

        result = await self.db.execute(
            select(ServiceSubcategory)
            .options(selectinload(ServiceSubcategory.checklist_items))
            .where(ServiceSubcategory.code == code)
        )
        return result.scalar_one_or_none()

    async def get_checklist_item_by_code(
        self, subcategory_id: UUID, item_code: str
    ) -> Optional[SubcategoryChecklistItem]:
        """Get checklist item from database by code."""
        if not self.db:
            return None

        result = await self.db.execute(
            select(SubcategoryChecklistItem)
            .where(SubcategoryChecklistItem.subcategory_id == subcategory_id)
            .where(SubcategoryChecklistItem.item_code == item_code)
        )
        return result.scalar_one_or_none()

    async def resolve_ids(self, match_result: MatchResult) -> MatchResult:
        """Resolve subcategory and item IDs from database."""
        if not self.db:
            return match_result

        # Get subcategory
        subcategory = await self.get_subcategory_by_code(match_result.subcategory_code)
        if subcategory:
            match_result.subcategory_id = subcategory.id

            # Get checklist item
            item = await self.get_checklist_item_by_code(
                subcategory.id, match_result.item_code
            )
            if item:
                match_result.item_id = item.id

        return match_result
