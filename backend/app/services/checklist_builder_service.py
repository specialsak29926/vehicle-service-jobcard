"""
Checklist Builder Service.

Assembles job card checklists from matched problems, grouping by subcategory
and providing a structured format for advisor review.
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.dealership_template import (
    ServiceType,
    SubcategoryCode,
    FreeServiceEligibility,
    ServiceSubcategory,
    SubcategoryChecklistItem,
    JobCardChecklist,
    VehicleServiceHistory,
)
from app.services.dealership_matching_service import (
    DealershipMatchingService,
    MatchResult,
    ServiceEligibility,
)
from app.db.dealership_patterns import SUBCATEGORY_CONFIG

logger = logging.getLogger(__name__)


@dataclass
class ChecklistItemEntry:
    """A single checklist item entry."""

    code: str
    name: str
    name_hi: Optional[str] = None
    is_checked: bool = False
    matched_by: Optional[str] = None
    match_confidence: Optional[float] = None
    matched_text: Optional[str] = None
    matched_pattern: Optional[str] = None
    specify_text: Optional[str] = None
    requires_specify: bool = False
    status: str = "pending"
    checklist_item_id: Optional[UUID] = None


@dataclass
class SubcategorySection:
    """A subcategory section in the checklist."""

    code: str
    name: str
    name_hi: Optional[str] = None
    default_service_type: str = "paid_service"
    display_order: int = 0
    items: List[ChecklistItemEntry] = field(default_factory=list)
    checked_count: int = 0
    total_count: int = 0
    subcategory_id: Optional[UUID] = None


@dataclass
class JobCardChecklistResult:
    """Complete job card checklist result."""

    job_card_id: Optional[UUID] = None
    overall_service_type: str = "paid_service"
    is_free_service: bool = False
    free_service_reason: Optional[str] = None
    service_number: int = 1
    sections: List[SubcategorySection] = field(default_factory=list)
    total_checked: int = 0
    total_items: int = 0
    free_service_count: int = 0
    paid_service_count: int = 0
    has_specify_entries: bool = False


class ChecklistBuilderService:
    """
    Service for building job card checklists from matched problems.

    Creates structured checklists organized by subcategory with:
    - Pre-filled checked items based on matched problems
    - Full checklist structure with unchecked items
    - Free/paid service counts
    - Specify entries for unmatched problems
    """

    def __init__(self, db: Optional[AsyncSession] = None):
        """
        Initialize the checklist builder.

        Args:
            db: Optional async database session
        """
        self.db = db
        self.matching_service = DealershipMatchingService(db)

    async def build_checklist(
        self,
        matched_problems: List[MatchResult],
        vehicle_id: Optional[UUID] = None,
        job_card_id: Optional[UUID] = None,
        include_unchecked: bool = True,
    ) -> JobCardChecklistResult:
        """
        Build a complete job card checklist from matched problems.

        Args:
            matched_problems: List of MatchResult from matching service
            vehicle_id: Optional vehicle ID for service eligibility check
            job_card_id: Optional job card ID
            include_unchecked: Whether to include unchecked items in checklist

        Returns:
            JobCardChecklistResult with complete checklist structure
        """
        # Group matched problems by subcategory
        matches_by_subcat: Dict[SubcategoryCode, List[MatchResult]] = {}
        for match in matched_problems:
            if match.subcategory_code not in matches_by_subcat:
                matches_by_subcat[match.subcategory_code] = []
            matches_by_subcat[match.subcategory_code].append(match)

        # Build sections for all subcategories
        sections: List[SubcategorySection] = []
        total_checked = 0
        total_items = 0
        free_count = 0
        paid_count = 0
        has_specify = False

        for subcat_code in SubcategoryCode:
            subcat_config = SUBCATEGORY_CONFIG.get(subcat_code, {})
            if not subcat_config:
                continue

            section = SubcategorySection(
                code=subcat_code.value,
                name=subcat_config.get("name", subcat_code.value),
                name_hi=subcat_config.get("name_hi"),
                default_service_type=subcat_config.get("default_service_type", "paid_service"),
                display_order=subcat_config.get("display_order", 0),
            )

            # Get subcategory ID from database if available
            if self.db:
                db_subcat = await self.matching_service.get_subcategory_by_code(subcat_code)
                if db_subcat:
                    section.subcategory_id = db_subcat.id

            # Get matched items for this subcategory
            subcat_matches = matches_by_subcat.get(subcat_code, [])
            matched_item_codes = set()

            # Add matched items
            for match in subcat_matches:
                matched_item_codes.add(match.item_code)

                entry = ChecklistItemEntry(
                    code=match.item_code,
                    name=match.item_name,
                    is_checked=True,
                    matched_by=match.match_method,
                    match_confidence=match.match_confidence,
                    matched_text=match.matched_text,
                    matched_pattern=match.matched_pattern,
                    specify_text=match.specify_text,
                    requires_specify=match.requires_specify,
                    status="pending",
                    checklist_item_id=match.item_id,
                )
                section.items.append(entry)
                section.checked_count += 1

                if match.requires_specify:
                    has_specify = True

            # Add unchecked items from config if requested
            if include_unchecked:
                for item_config in subcat_config.get("items", []):
                    if item_config["code"] not in matched_item_codes:
                        entry = ChecklistItemEntry(
                            code=item_config["code"],
                            name=item_config["name"],
                            name_hi=item_config.get("name_hi"),
                            is_checked=False,
                            requires_specify=item_config.get("requires_specify", False),
                            status="pending",
                        )
                        section.items.append(entry)

            section.total_count = len(section.items)
            total_checked += section.checked_count
            total_items += section.total_count

            # Only add sections with items
            if section.items:
                sections.append(section)

                # Count free vs paid based on service type
                if section.checked_count > 0:
                    if section.default_service_type == "free_service":
                        free_count += section.checked_count
                    else:
                        paid_count += section.checked_count

        # Sort sections by display order
        sections.sort(key=lambda s: s.display_order)

        # Determine overall service eligibility
        service_eligibility = None
        if vehicle_id and self.db:
            # Use first matched subcategory for eligibility check
            if matched_problems:
                service_eligibility = await self.matching_service.determine_service_eligibility(
                    vehicle_id, matched_problems[0].subcategory_code
                )

        result = JobCardChecklistResult(
            job_card_id=job_card_id,
            overall_service_type=(
                service_eligibility.service_type.value if service_eligibility else "paid_service"
            ),
            is_free_service=service_eligibility.is_free_service if service_eligibility else False,
            free_service_reason=(
                service_eligibility.free_service_reason.value
                if service_eligibility and service_eligibility.free_service_reason
                else None
            ),
            service_number=service_eligibility.service_number if service_eligibility else 1,
            sections=sections,
            total_checked=total_checked,
            total_items=total_items,
            free_service_count=free_count,
            paid_service_count=paid_count,
            has_specify_entries=has_specify,
        )

        return result

    async def save_checklist(
        self,
        job_card_id: UUID,
        checklist_result: JobCardChecklistResult,
    ) -> List[JobCardChecklist]:
        """
        Save checklist entries to database.

        Args:
            job_card_id: The job card ID
            checklist_result: The built checklist result

        Returns:
            List of saved JobCardChecklist entries
        """
        if not self.db:
            raise ValueError("Database session required to save checklist")

        saved_entries = []

        for section in checklist_result.sections:
            for item in section.items:
                if not item.is_checked:
                    continue  # Only save checked items

                entry = JobCardChecklist(
                    job_card_id=job_card_id,
                    subcategory_id=section.subcategory_id,
                    checklist_item_id=item.checklist_item_id,
                    is_checked=item.is_checked,
                    matched_by=item.matched_by,
                    match_confidence=item.match_confidence,
                    matched_text=item.matched_text,
                    matched_pattern=item.matched_pattern,
                    specify_text=item.specify_text,
                    is_specify_entry=item.requires_specify,
                    status=item.status,
                )
                self.db.add(entry)
                saved_entries.append(entry)

        await self.db.flush()
        return saved_entries

    def to_dict(self, result: JobCardChecklistResult) -> Dict[str, Any]:
        """
        Convert checklist result to dictionary for JSON serialization.

        Args:
            result: The checklist result

        Returns:
            Dictionary representation
        """
        return {
            "job_card_id": str(result.job_card_id) if result.job_card_id else None,
            "overall_service_type": result.overall_service_type,
            "is_free_service": result.is_free_service,
            "free_service_reason": result.free_service_reason,
            "service_number": result.service_number,
            "total_checked": result.total_checked,
            "total_items": result.total_items,
            "free_service_count": result.free_service_count,
            "paid_service_count": result.paid_service_count,
            "has_specify_entries": result.has_specify_entries,
            "sections": [
                {
                    "code": section.code,
                    "name": section.name,
                    "name_hi": section.name_hi,
                    "default_service_type": section.default_service_type,
                    "display_order": section.display_order,
                    "checked_count": section.checked_count,
                    "total_count": section.total_count,
                    "subcategory_id": str(section.subcategory_id) if section.subcategory_id else None,
                    "items": [
                        {
                            "code": item.code,
                            "name": item.name,
                            "name_hi": item.name_hi,
                            "is_checked": item.is_checked,
                            "matched_by": item.matched_by,
                            "match_confidence": item.match_confidence,
                            "matched_text": item.matched_text,
                            "specify_text": item.specify_text,
                            "requires_specify": item.requires_specify,
                            "status": item.status,
                            "checklist_item_id": str(item.checklist_item_id) if item.checklist_item_id else None,
                        }
                        for item in section.items
                    ],
                }
                for section in result.sections
            ],
        }

    async def get_empty_checklist(self) -> JobCardChecklistResult:
        """
        Get an empty checklist with all subcategories and items unchecked.

        Returns:
            JobCardChecklistResult with empty checklist
        """
        return await self.build_checklist(
            matched_problems=[],
            include_unchecked=True,
        )
