"""
Service Options API - Provides predefined options for structured job cards.

Endpoints:
- GET /options/maintenance - List maintenance options
- GET /options/repair - List repair options
- GET /options/checklists - List brand checklists
- GET /options/checklists/{brand}/{model} - Get checklist for specific vehicle
- GET /options/service-type-suggestion - Get suggested service type based on history
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_
from sqlalchemy.orm import selectinload
from pydantic import BaseModel
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.service_options import (
    MaintenanceOption,
    RepairOption,
    BrandChecklist,
    BrandChecklistItem,
    ServiceTypeRule,
    StructuredServiceType,
)
from app.models.vehicle import Vehicle

router = APIRouter()


# ============== Schemas ==============

class MaintenanceOptionResponse(BaseModel):
    """Response schema for maintenance option."""
    id: str
    name: str
    name_hindi: Optional[str]
    description: Optional[str]
    keywords: Optional[List[str]]
    display_order: int
    requires_specify: bool

    class Config:
        from_attributes = True


class RepairOptionResponse(BaseModel):
    """Response schema for repair option."""
    id: str
    name: str
    name_hindi: Optional[str]
    description: Optional[str]
    keywords: Optional[List[str]]
    display_order: int
    requires_specify: bool

    class Config:
        from_attributes = True


class ChecklistItemResponse(BaseModel):
    """Response schema for checklist item."""
    id: str
    category: str
    name: str
    name_hindi: Optional[str]
    description: Optional[str]
    min_value: Optional[str]
    max_value: Optional[str]
    unit: Optional[str]
    display_order: int

    class Config:
        from_attributes = True


class BrandChecklistResponse(BaseModel):
    """Response schema for brand checklist."""
    id: str
    brand: str
    model: Optional[str]
    name: str
    description: Optional[str]
    is_default: bool
    items: List[ChecklistItemResponse]

    class Config:
        from_attributes = True


class BrandChecklistSummary(BaseModel):
    """Summary of available checklists without items."""
    id: str
    brand: str
    model: Optional[str]
    name: str
    is_default: bool

    class Config:
        from_attributes = True


class MaintenanceOptionsListResponse(BaseModel):
    """List response for maintenance options."""
    options: List[MaintenanceOptionResponse]
    total: int


class RepairOptionsListResponse(BaseModel):
    """List response for repair options."""
    options: List[RepairOptionResponse]
    total: int


class ChecklistsListResponse(BaseModel):
    """List response for brand checklists."""
    checklists: List[BrandChecklistSummary]
    total: int


class ServiceTypeSuggestionResponse(BaseModel):
    """Response for service type suggestion."""
    suggested_service_type: str
    service_count: int
    confidence: str  # "high", "medium", "low"
    reason: str


class AllOptionsResponse(BaseModel):
    """Combined response with all options for job card form."""
    maintenance_options: List[MaintenanceOptionResponse]
    repair_options: List[RepairOptionResponse]
    checklist: Optional[BrandChecklistResponse]
    suggested_service_type: Optional[str]
    service_type_reason: Optional[str]


# ============== Endpoints ==============

@router.get("/maintenance", response_model=MaintenanceOptionsListResponse)
async def list_maintenance_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all active maintenance options.
    Returns system defaults (tenant_id = NULL) and tenant-specific options.
    """
    result = await db.execute(
        select(MaintenanceOption)
        .where(MaintenanceOption.is_active == True)
        .where(
            or_(
                MaintenanceOption.tenant_id == None,  # System defaults
                MaintenanceOption.tenant_id == current_user.tenant_id,  # Tenant specific
            )
        )
        .order_by(MaintenanceOption.display_order)
    )
    options = result.scalars().all()

    return MaintenanceOptionsListResponse(
        options=[
            MaintenanceOptionResponse(
                id=opt.id,
                name=opt.name,
                name_hindi=opt.name_hindi,
                description=opt.description,
                keywords=opt.keywords,
                display_order=opt.display_order,
                requires_specify=opt.requires_specify,
            )
            for opt in options
        ],
        total=len(options),
    )


@router.get("/repair", response_model=RepairOptionsListResponse)
async def list_repair_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all active repair options with keywords for AI matching.
    Returns system defaults (tenant_id = NULL) and tenant-specific options.
    """
    result = await db.execute(
        select(RepairOption)
        .where(RepairOption.is_active == True)
        .where(
            or_(
                RepairOption.tenant_id == None,  # System defaults
                RepairOption.tenant_id == current_user.tenant_id,  # Tenant specific
            )
        )
        .order_by(RepairOption.display_order)
    )
    options = result.scalars().all()

    return RepairOptionsListResponse(
        options=[
            RepairOptionResponse(
                id=opt.id,
                name=opt.name,
                name_hindi=opt.name_hindi,
                description=opt.description,
                keywords=opt.keywords,
                display_order=opt.display_order,
                requires_specify=opt.requires_specify,
            )
            for opt in options
        ],
        total=len(options),
    )


@router.get("/checklists", response_model=ChecklistsListResponse)
async def list_brand_checklists(
    brand: Optional[str] = Query(None, description="Filter by brand"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all available brand checklists.
    Optionally filter by brand.
    """
    query = (
        select(BrandChecklist)
        .where(BrandChecklist.is_active == True)
        .where(
            or_(
                BrandChecklist.tenant_id == None,  # System defaults
                BrandChecklist.tenant_id == current_user.tenant_id,  # Tenant specific
            )
        )
    )

    if brand:
        query = query.where(BrandChecklist.brand.ilike(brand))

    query = query.order_by(BrandChecklist.display_order)

    result = await db.execute(query)
    checklists = result.scalars().all()

    return ChecklistsListResponse(
        checklists=[
            BrandChecklistSummary(
                id=cl.id,
                brand=cl.brand,
                model=cl.model,
                name=cl.name,
                is_default=cl.is_default,
            )
            for cl in checklists
        ],
        total=len(checklists),
    )


@router.get("/checklists/{checklist_id}", response_model=BrandChecklistResponse)
async def get_checklist(
    checklist_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get a specific checklist with all its items.
    """
    result = await db.execute(
        select(BrandChecklist)
        .where(BrandChecklist.id == checklist_id)
        .where(BrandChecklist.is_active == True)
        .options(selectinload(BrandChecklist.items))
    )
    checklist = result.scalar_one_or_none()

    if not checklist:
        raise HTTPException(status_code=404, detail="Checklist not found")

    active_items = [
        ChecklistItemResponse(
            id=item.id,
            category=item.category,
            name=item.name,
            name_hindi=item.name_hindi,
            description=item.description,
            min_value=item.min_value,
            max_value=item.max_value,
            unit=item.unit,
            display_order=item.display_order,
        )
        for item in checklist.items
        if item.is_active
    ]

    return BrandChecklistResponse(
        id=checklist.id,
        brand=checklist.brand,
        model=checklist.model,
        name=checklist.name,
        description=checklist.description,
        is_default=checklist.is_default,
        items=sorted(active_items, key=lambda x: x.display_order),
    )


@router.get("/checklist-for-vehicle/{vehicle_id}", response_model=BrandChecklistResponse)
async def get_checklist_for_vehicle(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get the appropriate checklist for a specific vehicle.
    Searches in order: brand+model specific → brand generic → default generic.
    """
    # Get vehicle details
    vehicle_result = await db.execute(
        select(Vehicle).where(Vehicle.id == vehicle_id)
    )
    vehicle = vehicle_result.scalar_one_or_none()

    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    # Try to find checklist: brand+model → brand generic → default
    checklist = None

    # 1. Try brand + model specific
    if vehicle.make and vehicle.model:
        result = await db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.brand.ilike(vehicle.make))
            .where(BrandChecklist.model.ilike(vehicle.model))
            .options(selectinload(BrandChecklist.items))
        )
        checklist = result.scalar_one_or_none()

    # 2. Try brand generic (model = NULL)
    if not checklist and vehicle.make:
        result = await db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.brand.ilike(vehicle.make))
            .where(BrandChecklist.model == None)
            .options(selectinload(BrandChecklist.items))
        )
        checklist = result.scalar_one_or_none()

    # 3. Fall back to default generic
    if not checklist:
        result = await db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.is_default == True)
            .options(selectinload(BrandChecklist.items))
        )
        checklist = result.scalar_one_or_none()

    if not checklist:
        raise HTTPException(
            status_code=404,
            detail=f"No checklist found for vehicle: {vehicle.make} {vehicle.model}"
        )

    active_items = [
        ChecklistItemResponse(
            id=item.id,
            category=item.category,
            name=item.name,
            name_hindi=item.name_hindi,
            description=item.description,
            min_value=item.min_value,
            max_value=item.max_value,
            unit=item.unit,
            display_order=item.display_order,
        )
        for item in checklist.items
        if item.is_active
    ]

    return BrandChecklistResponse(
        id=checklist.id,
        brand=checklist.brand,
        model=checklist.model,
        name=checklist.name,
        description=checklist.description,
        is_default=checklist.is_default,
        items=sorted(active_items, key=lambda x: x.display_order),
    )


@router.get("/service-type-suggestion/{vehicle_id}", response_model=ServiceTypeSuggestionResponse)
async def get_service_type_suggestion(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get suggested service type based on vehicle service history.
    Uses service type rules to determine if Free Service 1/2/3 or Paid Service.
    """
    from app.models.job_card import JobCard, JobCardStatus

    # Count completed services for this vehicle
    result = await db.execute(
        select(JobCard)
        .where(JobCard.vehicle_id == vehicle_id)
        .where(JobCard.status == JobCardStatus.COMPLETED)
    )
    completed_jobs = result.scalars().all()
    service_count = len(completed_jobs)

    # Get applicable service type rule
    result = await db.execute(
        select(ServiceTypeRule)
        .where(ServiceTypeRule.is_active == True)
        .where(
            or_(
                ServiceTypeRule.tenant_id == None,
                ServiceTypeRule.tenant_id == current_user.tenant_id,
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
        reason = f"Based on {service_count} previous service(s)"
    else:
        # Default to paid service if no rule matches
        service_type = StructuredServiceType.PAID_SERVICE.value
        confidence = "low"
        reason = "No matching rule found, defaulting to paid service"

    return ServiceTypeSuggestionResponse(
        suggested_service_type=service_type,
        service_count=service_count,
        confidence=confidence,
        reason=reason,
    )


@router.get("/all-for-vehicle/{vehicle_id}", response_model=AllOptionsResponse)
async def get_all_options_for_vehicle(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get all options needed to populate the structured job card form for a vehicle.
    Includes maintenance options, repair options, appropriate checklist, and service type suggestion.
    """
    from app.models.job_card import JobCard, JobCardStatus

    # Get vehicle
    vehicle_result = await db.execute(
        select(Vehicle).where(Vehicle.id == vehicle_id)
    )
    vehicle = vehicle_result.scalar_one_or_none()

    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    # Get maintenance options
    maint_result = await db.execute(
        select(MaintenanceOption)
        .where(MaintenanceOption.is_active == True)
        .where(
            or_(
                MaintenanceOption.tenant_id == None,
                MaintenanceOption.tenant_id == current_user.tenant_id,
            )
        )
        .order_by(MaintenanceOption.display_order)
    )
    maintenance_options = maint_result.scalars().all()

    # Get repair options
    repair_result = await db.execute(
        select(RepairOption)
        .where(RepairOption.is_active == True)
        .where(
            or_(
                RepairOption.tenant_id == None,
                RepairOption.tenant_id == current_user.tenant_id,
            )
        )
        .order_by(RepairOption.display_order)
    )
    repair_options = repair_result.scalars().all()

    # Get appropriate checklist for vehicle
    checklist = None

    # Try brand + model specific
    if vehicle.make and vehicle.model:
        result = await db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.brand.ilike(vehicle.make))
            .where(BrandChecklist.model.ilike(vehicle.model))
            .options(selectinload(BrandChecklist.items))
        )
        checklist = result.scalar_one_or_none()

    # Try brand generic
    if not checklist and vehicle.make:
        result = await db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.brand.ilike(vehicle.make))
            .where(BrandChecklist.model == None)
            .options(selectinload(BrandChecklist.items))
        )
        checklist = result.scalar_one_or_none()

    # Fall back to default
    if not checklist:
        result = await db.execute(
            select(BrandChecklist)
            .where(BrandChecklist.is_active == True)
            .where(BrandChecklist.is_default == True)
            .options(selectinload(BrandChecklist.items))
        )
        checklist = result.scalar_one_or_none()

    # Get service type suggestion
    completed_result = await db.execute(
        select(JobCard)
        .where(JobCard.vehicle_id == vehicle_id)
        .where(JobCard.status == JobCardStatus.COMPLETED)
    )
    completed_jobs = completed_result.scalars().all()
    service_count = len(completed_jobs)

    rule_result = await db.execute(
        select(ServiceTypeRule)
        .where(ServiceTypeRule.is_active == True)
        .where(
            or_(
                ServiceTypeRule.tenant_id == None,
                ServiceTypeRule.tenant_id == current_user.tenant_id,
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
    rule = rule_result.scalar_one_or_none()

    suggested_service_type = None
    service_type_reason = None

    if rule:
        suggested_service_type = rule.suggested_service_type
        service_type_reason = f"Based on {service_count} previous service(s)"

    # Build checklist response
    checklist_response = None
    if checklist:
        active_items = [
            ChecklistItemResponse(
                id=item.id,
                category=item.category,
                name=item.name,
                name_hindi=item.name_hindi,
                description=item.description,
                min_value=item.min_value,
                max_value=item.max_value,
                unit=item.unit,
                display_order=item.display_order,
            )
            for item in checklist.items
            if item.is_active
        ]
        checklist_response = BrandChecklistResponse(
            id=checklist.id,
            brand=checklist.brand,
            model=checklist.model,
            name=checklist.name,
            description=checklist.description,
            is_default=checklist.is_default,
            items=sorted(active_items, key=lambda x: x.display_order),
        )

    return AllOptionsResponse(
        maintenance_options=[
            MaintenanceOptionResponse(
                id=opt.id,
                name=opt.name,
                name_hindi=opt.name_hindi,
                description=opt.description,
                keywords=opt.keywords,
                display_order=opt.display_order,
                requires_specify=opt.requires_specify,
            )
            for opt in maintenance_options
        ],
        repair_options=[
            RepairOptionResponse(
                id=opt.id,
                name=opt.name,
                name_hindi=opt.name_hindi,
                description=opt.description,
                keywords=opt.keywords,
                display_order=opt.display_order,
                requires_specify=opt.requires_specify,
            )
            for opt in repair_options
        ],
        checklist=checklist_response,
        suggested_service_type=suggested_service_type,
        service_type_reason=service_type_reason,
    )
