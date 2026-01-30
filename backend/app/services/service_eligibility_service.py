"""
Service Eligibility Service.

Manages vehicle service history and determines free/paid service eligibility.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import date, datetime
from typing import Optional, List
from dataclasses import dataclass

from app.models.dealership_template import (
    VehicleServiceHistory,
    ServiceType,
    FreeServiceEligibility,
    SubcategoryCode,
)
from app.models.job_card import JobCard
from app.models.vehicle import Vehicle


# Business rule: First N services are free
FREE_SERVICE_COUNT = 3

# Subcategories excluded from free service
EXCLUDED_FROM_FREE_SERVICE = {SubcategoryCode.OTHER_REPAIRS}

# Subcategories eligible for warranty coverage
WARRANTY_ELIGIBLE_SUBCATEGORIES = {
    SubcategoryCode.ENGINE_REPAIR,
    SubcategoryCode.TRANSMISSION_REPAIR,
}


@dataclass
class ServiceEligibilityResult:
    """Result of service eligibility check."""
    service_type: ServiceType
    is_free_service: bool
    free_service_reason: Optional[FreeServiceEligibility]
    service_number: int
    services_remaining_free: int
    warranty_status: Optional[str] = None


class ServiceEligibilityService:
    """Manages vehicle service history and free/paid eligibility."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_service_history(
        self,
        vehicle_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> List[VehicleServiceHistory]:
        """Get service history for a vehicle."""
        query = (
            select(VehicleServiceHistory)
            .where(VehicleServiceHistory.vehicle_id == vehicle_id)
            .order_by(VehicleServiceHistory.service_number.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_service_count(self, vehicle_id: UUID) -> int:
        """Get total number of completed services for a vehicle."""
        query = select(func.count(VehicleServiceHistory.id)).where(
            VehicleServiceHistory.vehicle_id == vehicle_id
        )
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def get_next_service_number(self, vehicle_id: UUID) -> int:
        """Get the next service number for a vehicle."""
        count = await self.get_service_count(vehicle_id)
        return count + 1

    async def check_eligibility(
        self,
        vehicle_id: UUID,
        subcategory_codes: Optional[List[str]] = None,
    ) -> ServiceEligibilityResult:
        """
        Check service eligibility for a vehicle.

        Args:
            vehicle_id: The vehicle UUID
            subcategory_codes: List of subcategory codes being serviced

        Returns:
            ServiceEligibilityResult with eligibility details
        """
        # Get service count
        service_count = await self.get_service_count(vehicle_id)
        next_service_number = service_count + 1

        # Check warranty status (simplified - could be enhanced)
        warranty_status = await self._get_warranty_status(vehicle_id)

        # Calculate remaining free services
        services_remaining_free = max(0, FREE_SERVICE_COUNT - service_count)

        # Determine if this service is free
        is_free_service = False
        free_service_reason = FreeServiceEligibility.NOT_ELIGIBLE
        service_type = ServiceType.PAID_SERVICE

        # Check if any subcategory is excluded from free service
        has_excluded_subcategory = False
        has_warranty_eligible = False

        if subcategory_codes:
            for code_str in subcategory_codes:
                try:
                    code = SubcategoryCode(code_str) if isinstance(code_str, str) else code_str
                    if code in EXCLUDED_FROM_FREE_SERVICE:
                        has_excluded_subcategory = True
                    if code in WARRANTY_ELIGIBLE_SUBCATEGORIES:
                        has_warranty_eligible = True
                except (ValueError, KeyError):
                    pass

        # Apply eligibility rules
        if service_count < FREE_SERVICE_COUNT and not has_excluded_subcategory:
            # First 3 services are free
            is_free_service = True
            service_type = ServiceType.FREE_SERVICE

            if service_count == 0:
                free_service_reason = FreeServiceEligibility.FIRST_SERVICE
            elif service_count == 1:
                free_service_reason = FreeServiceEligibility.SECOND_SERVICE
            elif service_count == 2:
                free_service_reason = FreeServiceEligibility.THIRD_SERVICE

        elif has_warranty_eligible and warranty_status == "active":
            # Warranty coverage for major repairs
            is_free_service = True
            service_type = ServiceType.FREE_SERVICE
            free_service_reason = FreeServiceEligibility.WARRANTY_COVERAGE

        return ServiceEligibilityResult(
            service_type=service_type,
            is_free_service=is_free_service,
            free_service_reason=free_service_reason,
            service_number=next_service_number,
            services_remaining_free=services_remaining_free,
            warranty_status=warranty_status,
        )

    async def _get_warranty_status(self, vehicle_id: UUID) -> Optional[str]:
        """
        Get warranty status for a vehicle.

        Returns: "active", "expired", or None if unknown
        """
        # Check if there's a recent service with warranty info
        query = (
            select(VehicleServiceHistory)
            .where(VehicleServiceHistory.vehicle_id == vehicle_id)
            .where(VehicleServiceHistory.warranty_expiry_date.isnot(None))
            .order_by(VehicleServiceHistory.service_date.desc())
            .limit(1)
        )
        result = await self.db.execute(query)
        history = result.scalar_one_or_none()

        if history and history.warranty_expiry_date:
            if history.warranty_expiry_date >= date.today():
                return "active"
            else:
                return "expired"

        return None

    async def record_service_completion(
        self,
        job_card_id: UUID,
        mileage: Optional[int] = None,
        warranty_expiry: Optional[date] = None,
        notes: Optional[str] = None,
    ) -> VehicleServiceHistory:
        """
        Record a service completion when a job card is approved.

        Args:
            job_card_id: The approved job card UUID
            mileage: Optional mileage at service
            warranty_expiry: Optional warranty expiry date
            notes: Optional notes

        Returns:
            Created VehicleServiceHistory record
        """
        # Get job card with vehicle info
        query = (
            select(JobCard)
            .options(selectinload(JobCard.vehicle))
            .where(JobCard.id == job_card_id)
        )
        result = await self.db.execute(query)
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        vehicle_id = job_card.vehicle_id

        # Get next service number
        next_service_number = await self.get_next_service_number(vehicle_id)

        # Determine service type from job card
        service_type = job_card.overall_service_type or ServiceType.PAID_SERVICE
        is_free = job_card.is_free_service or False
        free_reason = job_card.free_service_reason

        # Create service history record
        history = VehicleServiceHistory(
            vehicle_id=vehicle_id,
            job_card_id=job_card_id,
            service_number=next_service_number,
            service_type=service_type,
            service_date=date.today(),
            mileage_at_service=mileage,
            is_free_service=is_free,
            free_service_reason=free_reason,
            warranty_expiry_date=warranty_expiry,
            notes=notes,
        )

        self.db.add(history)
        await self.db.commit()
        await self.db.refresh(history)

        # Update job card with service number
        job_card.service_number = next_service_number
        await self.db.commit()

        return history

    async def get_eligibility_for_job_card(
        self,
        job_card_id: UUID,
    ) -> ServiceEligibilityResult:
        """
        Get service eligibility for a specific job card.

        Uses the job card's issues to determine subcategory codes.
        """
        # Get job card with issues
        query = (
            select(JobCard)
            .options(selectinload(JobCard.issues))
            .where(JobCard.id == job_card_id)
        )
        result = await self.db.execute(query)
        job_card = result.scalar_one_or_none()

        if not job_card:
            raise ValueError(f"Job card {job_card_id} not found")

        # Extract subcategory codes from issues
        subcategory_codes = []
        for issue in job_card.issues:
            if issue.determined_service_type:
                subcategory_codes.append(issue.determined_service_type.value)

        return await self.check_eligibility(
            job_card.vehicle_id,
            subcategory_codes,
        )
