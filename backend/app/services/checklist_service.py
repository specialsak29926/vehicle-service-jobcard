"""
Checklist Service.

Manages JobCardChecklist entries - CRUD operations, completion workflow.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

from app.models.dealership_template import (
    JobCardChecklist,
    ServiceSubcategory,
    SubcategoryChecklistItem,
    ServiceType,
    SubcategoryCode,
)
from app.models.job_card import JobCard
from app.db.dealership_patterns import SUBCATEGORY_CONFIG


@dataclass
class ChecklistItemEntry:
    """A single item in the checklist."""
    code: str
    name: str
    name_hi: Optional[str] = None
    is_checked: bool = False
    matched_by: Optional[str] = None
    match_confidence: Optional[float] = None
    matched_text: Optional[str] = None
    specify_text: Optional[str] = None
    requires_specify: bool = False
    status: str = "pending"
    checklist_item_id: Optional[UUID] = None
    entry_id: Optional[UUID] = None


@dataclass
class ChecklistSection:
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
    """Complete job card checklist response."""
    job_card_id: UUID
    overall_service_type: str = "paid_service"
    is_free_service: bool = False
    free_service_reason: Optional[str] = None
    service_number: int = 1
    sections: List[ChecklistSection] = field(default_factory=list)
    total_checked: int = 0
    total_items: int = 0
    free_service_count: int = 0
    paid_service_count: int = 0
    has_specify_entries: bool = False
    checklist_completed: bool = False
    checklist_completed_at: Optional[datetime] = None


class ChecklistService:
    """Manages JobCardChecklist entries."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_checklist_entries(
        self,
        job_card_id: UUID,
        match_results: List[Any],  # List[MatchResult] from dealership_matching_service
    ) -> List[JobCardChecklist]:
        """
        Create JobCardChecklist entries from match results.

        Args:
            job_card_id: The job card UUID
            match_results: List of MatchResult from DealershipMatchingService

        Returns:
            List of created JobCardChecklist entries
        """
        # First, delete any existing checklist entries for this job card
        await self.db.execute(
            delete(JobCardChecklist).where(JobCardChecklist.job_card_id == job_card_id)
        )

        # Get subcategory IDs from database
        subcategory_map = await self._get_subcategory_map()
        item_map = await self._get_checklist_item_map()

        entries = []
        for match in match_results:
            # Resolve subcategory_id
            subcategory_id = None
            if hasattr(match, 'subcategory_code'):
                code = match.subcategory_code
                if isinstance(code, str):
                    subcategory_id = subcategory_map.get(code)
                else:
                    subcategory_id = subcategory_map.get(code.value)

            # Resolve checklist_item_id
            checklist_item_id = None
            if hasattr(match, 'item_code') and match.item_code:
                checklist_item_id = item_map.get(match.item_code)

            # Create entry
            entry = JobCardChecklist(
                job_card_id=job_card_id,
                subcategory_id=subcategory_id,
                checklist_item_id=checklist_item_id,
                is_checked=True,
                matched_by=getattr(match, 'match_method', 'unknown'),
                match_confidence=getattr(match, 'match_confidence', 0.0),
                matched_text=getattr(match, 'matched_text', None),
                matched_pattern=getattr(match, 'matched_pattern', None),
                specify_text=getattr(match, 'specify_text', None),
                is_specify_entry=getattr(match, 'requires_specify', False),
                status="pending",
            )
            self.db.add(entry)
            entries.append(entry)

        await self.db.commit()

        # Refresh all entries
        for entry in entries:
            await self.db.refresh(entry)

        return entries

    async def get_checklist(
        self,
        job_card_id: UUID,
    ) -> JobCardChecklistResult:
        """
        Get the complete checklist for a job card.

        Combines persisted entries with the full checklist template.
        """
        # Get job card
        query = select(JobCard).where(JobCard.id == job_card_id)
        result = await self.db.execute(query)
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        # Get persisted checklist entries
        entries_query = (
            select(JobCardChecklist)
            .options(
                selectinload(JobCardChecklist.subcategory),
                selectinload(JobCardChecklist.checklist_item),
            )
            .where(JobCardChecklist.job_card_id == job_card_id)
        )
        entries_result = await self.db.execute(entries_query)
        entries = list(entries_result.scalars().all())

        # Build sections from config with entry data
        sections = await self._build_sections_with_entries(entries)

        # Calculate totals
        total_checked = sum(s.checked_count for s in sections)
        total_items = sum(s.total_count for s in sections)
        has_specify = any(
            item.specify_text for section in sections for item in section.items
        )

        # Count free vs paid
        free_count = sum(
            1 for s in sections
            if s.default_service_type == "free_service" and s.checked_count > 0
        )
        paid_count = sum(
            1 for s in sections
            if s.default_service_type != "free_service" and s.checked_count > 0
        )

        return JobCardChecklistResult(
            job_card_id=job_card_id,
            overall_service_type=job_card.overall_service_type.value if job_card.overall_service_type else "paid_service",
            is_free_service=job_card.is_free_service or False,
            free_service_reason=job_card.free_service_reason.value if job_card.free_service_reason else None,
            service_number=job_card.service_number or 1,
            sections=sections,
            total_checked=total_checked,
            total_items=total_items,
            free_service_count=free_count,
            paid_service_count=paid_count,
            has_specify_entries=has_specify,
            checklist_completed=job_card.checklist_completed or False,
            checklist_completed_at=job_card.checklist_completed_at,
        )

    async def get_entry(self, entry_id: UUID) -> Optional[JobCardChecklist]:
        """Get a single checklist entry."""
        query = (
            select(JobCardChecklist)
            .options(
                selectinload(JobCardChecklist.subcategory),
                selectinload(JobCardChecklist.checklist_item),
            )
            .where(JobCardChecklist.id == entry_id)
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def update_entry(
        self,
        entry_id: UUID,
        is_checked: Optional[bool] = None,
        specify_text: Optional[str] = None,
        status: Optional[str] = None,
        technician_notes: Optional[str] = None,
        service_type_override: Optional[ServiceType] = None,
    ) -> Optional[JobCardChecklist]:
        """Update a checklist entry."""
        entry = await self.get_entry(entry_id)
        if not entry:
            return None

        if is_checked is not None:
            entry.is_checked = is_checked
        if specify_text is not None:
            entry.specify_text = specify_text
        if status is not None:
            entry.status = status
        if technician_notes is not None:
            entry.technician_notes = technician_notes
        if service_type_override is not None:
            entry.service_type_override = service_type_override

        await self.db.commit()
        await self.db.refresh(entry)
        return entry

    async def delete_entry(self, entry_id: UUID) -> bool:
        """Delete a checklist entry."""
        entry = await self.get_entry(entry_id)
        if not entry:
            return False

        await self.db.delete(entry)
        await self.db.commit()
        return True

    async def add_specify_entry(
        self,
        job_card_id: UUID,
        subcategory_code: str,
        specify_text: str,
        checklist_item_id: Optional[UUID] = None,
    ) -> JobCardChecklist:
        """Add a custom 'specify' entry to the checklist."""
        subcategory_map = await self._get_subcategory_map()
        subcategory_id = subcategory_map.get(subcategory_code)

        entry = JobCardChecklist(
            job_card_id=job_card_id,
            subcategory_id=subcategory_id,
            checklist_item_id=checklist_item_id,
            is_checked=True,
            matched_by="manual",
            match_confidence=1.0,
            specify_text=specify_text,
            is_specify_entry=True,
            status="pending",
        )
        self.db.add(entry)
        await self.db.commit()
        await self.db.refresh(entry)
        return entry

    async def complete_checklist(
        self,
        job_card_id: UUID,
        completed_by_id: UUID,
    ) -> JobCard:
        """Mark the checklist as completed."""
        # Get job card
        query = select(JobCard).where(JobCard.id == job_card_id)
        result = await self.db.execute(query)
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        # Update completion status
        job_card.checklist_completed = True
        job_card.checklist_completed_at = datetime.utcnow()

        # Update all entries to completed status
        entries_query = select(JobCardChecklist).where(
            JobCardChecklist.job_card_id == job_card_id
        )
        entries_result = await self.db.execute(entries_query)
        entries = entries_result.scalars().all()

        for entry in entries:
            if entry.is_checked and entry.status == "pending":
                entry.status = "completed"
                entry.completed_at = datetime.utcnow()
                entry.completed_by_id = completed_by_id

        await self.db.commit()
        await self.db.refresh(job_card)
        return job_card

    async def _get_subcategory_map(self) -> Dict[str, UUID]:
        """Get mapping of subcategory codes to IDs."""
        query = select(ServiceSubcategory)
        result = await self.db.execute(query)
        subcategories = result.scalars().all()
        return {s.code.value: s.id for s in subcategories}

    async def _get_checklist_item_map(self) -> Dict[str, UUID]:
        """Get mapping of item codes to IDs."""
        query = select(SubcategoryChecklistItem)
        result = await self.db.execute(query)
        items = result.scalars().all()
        return {i.item_code: i.id for i in items}

    async def _build_sections_with_entries(
        self,
        entries: List[JobCardChecklist],
    ) -> List[ChecklistSection]:
        """Build checklist sections from config with entry data."""
        # Create entry lookup by item code
        entry_by_item: Dict[str, JobCardChecklist] = {}
        specify_entries: List[JobCardChecklist] = []

        for entry in entries:
            if entry.is_specify_entry:
                specify_entries.append(entry)
            elif entry.checklist_item and entry.checklist_item.item_code:
                entry_by_item[entry.checklist_item.item_code] = entry

        sections = []

        for code, config in SUBCATEGORY_CONFIG.items():
            items = []
            checked_count = 0

            for item_config in config.get("items", []):
                item_code = item_config.get("code", "")
                entry = entry_by_item.get(item_code)

                is_checked = entry.is_checked if entry else False
                if is_checked:
                    checked_count += 1

                items.append(ChecklistItemEntry(
                    code=item_code,
                    name=item_config.get("name", ""),
                    name_hi=item_config.get("name_hi"),
                    is_checked=is_checked,
                    matched_by=entry.matched_by if entry else None,
                    match_confidence=entry.match_confidence if entry else None,
                    matched_text=entry.matched_text if entry else None,
                    specify_text=entry.specify_text if entry else None,
                    requires_specify=item_config.get("requires_specify", False),
                    status=entry.status if entry else "pending",
                    checklist_item_id=entry.checklist_item_id if entry else None,
                    entry_id=entry.id if entry else None,
                ))

            # Add specify entries for this subcategory
            for specify_entry in specify_entries:
                if specify_entry.subcategory and specify_entry.subcategory.code.value == code.value:
                    checked_count += 1
                    items.append(ChecklistItemEntry(
                        code="SPECIFY",
                        name="Other (Specify)",
                        name_hi="अन्य (निर्दिष्ट करें)",
                        is_checked=True,
                        matched_by=specify_entry.matched_by,
                        match_confidence=specify_entry.match_confidence,
                        matched_text=specify_entry.matched_text,
                        specify_text=specify_entry.specify_text,
                        requires_specify=True,
                        status=specify_entry.status,
                        entry_id=specify_entry.id,
                    ))

            sections.append(ChecklistSection(
                code=code.value,
                name=config.get("name", ""),
                name_hi=config.get("name_hi"),
                default_service_type=config.get("default_service_type", ServiceType.PAID_SERVICE).value,
                display_order=config.get("display_order", 0),
                items=items,
                checked_count=checked_count,
                total_count=len(items),
            ))

        # Sort by display order
        sections.sort(key=lambda s: s.display_order)

        return sections
