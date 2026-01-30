"""
Job Card Levels API - 3-Tier Structured Job Card System.

Endpoints for managing the progression of job cards through:
- Customer Level (raw input)
- Dealer Level (AI-processed, structured)
- Technician Level (inspection + quote)

Also includes inspection and approval workflows.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Body, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from decimal import Decimal

from app.core.database import get_db
from app.api.deps import get_current_user, require_write_access
from app.models.user import User
from app.models.job_card import JobCard, JobCardLevel, JobCardStatus, FuelLevel, WarrantyType
from app.services.dealer_jobcard_service import DealerJobCardService
from app.services.ai_selection_service import AISelectionService
from app.schemas.job_card import JobCardResponse, JobCardListResponse
from app.services.body_diagram_service import resolve_marks_from_vlm, generate_condition_summary, generate_notes_from_vlm

import structlog
logger = structlog.get_logger()

router = APIRouter(prefix="/job-cards/levels", tags=["Job Card Levels"])


# =============================================================================
# Helper Functions
# =============================================================================

# Mapping of selection IDs to human-readable names
MAINTENANCE_OPTIONS = {
    "tune_up": "Tune Up",
    "wheel_alignment": "Wheel Alignment",
    "tyre_balancing": "Tyre Balancing",
    "oil_change": "Oil Change",
    "air_filter": "Air Filter",
    "brake_inspection": "Brake Inspection",
    "battery_check": "Battery Check",
    "fluid_top_up": "Fluid Top Up",
    "other_maintenance": "Other Maintenance",
}

REPAIR_OPTIONS = {
    "brakes": "Brakes",
    "ac_cooling": "AC / Cooling",
    "suspension": "Suspension",
    "engine_repair": "Engine Repair",
    "transmission": "Transmission",
    "electrical": "Electrical",
    "body_work": "Body Work",
    "exhaust": "Exhaust",
    "steering": "Steering",
    "clutch": "Clutch",
    "other_repair": "Other Repair",
}


def _convert_selections_to_objects(selections: Optional[List[str]], selection_type: str) -> Optional[List[dict]]:
    """Convert selection string IDs to full objects for Android client."""
    if selections is None:
        return None

    options_map = MAINTENANCE_OPTIONS if selection_type == "maintenance" else REPAIR_OPTIONS

    result = []
    for item in selections:
        if isinstance(item, str):
            # Convert string ID to object
            result.append({
                "id": item,
                "name": options_map.get(item, item.replace("_", " ").title()),
                "selected": True,
                "ai_suggested": True,  # These came from AI, so they're AI-suggested
            })
        elif isinstance(item, dict):
            # Already an object, pass through
            result.append(item)

    return result if result else None


def _format_inspection_findings(findings) -> Optional[list]:
    """Format raw inspection findings JSON to match Android InspectionFindingResponse schema."""
    if not findings:
        return None

    formatted = []
    for f in findings:
        if isinstance(f, dict):
            # Map checklist_item_id to item_name for Android compatibility
            item_id = f.get("checklist_item_id", "")
            item_name = f.get("item_name") or item_id.replace("_", " ").title()

            # Format parts to match PartItemResponse schema
            parts = []
            for p in (f.get("parts") or []):
                if isinstance(p, dict):
                    parts.append({
                        "name": p.get("name", ""),
                        "price": float(p.get("price", 0)),
                        "quantity": int(p.get("quantity", p.get("qty", 1))),
                    })

            formatted.append({
                "item_name": item_name,
                "status": f.get("status", "ok"),
                "reading": f.get("reading"),
                "severity": f.get("severity"),
                "parts": parts if parts else None,
                "labor_hours": float(f.get("labor_hours", 0)) if f.get("labor_hours") else None,
            })

    return formatted if formatted else None


def _job_card_to_response(jc: JobCard) -> dict:
    """Convert a JobCard model to dict for JobCardResponse schema."""
    vehicle = jc.vehicle

    # Build vehicle dict if available
    vehicle_dict = None
    if vehicle or jc.vehicle_registration_collected:
        vehicle_dict = {
            "id": str(vehicle.id) if vehicle else None,
            "registration_number": jc.vehicle_registration_collected or (vehicle.registration_no if vehicle else None),
            "make": jc.vehicle_make_collected or (vehicle.make if vehicle else None),
            "model": jc.vehicle_model_collected or (vehicle.model if vehicle else None),
            "year": jc.vehicle_year_collected or (vehicle.year if vehicle else None),
            "customer_name": jc.customer_name or (vehicle.customer_name if vehicle else None),
            "customer_phone": jc.customer_phone or (vehicle.customer_phone if vehicle else None),
        }

    return {
        "id": str(jc.id),
        "vehicle": vehicle_dict,
        "advisor_id": str(jc.advisor_id) if jc.advisor_id else None,
        "advisor_name": None,
        "input_type": jc.input_type.value if jc.input_type else "audio",
        "text_input": jc.text_input,
        "transcript": jc.transcript,
        "status": jc.status.value if jc.status else "draft",
        "ai_summary": jc.ai_summary,
        "priority_level": jc.priority_level.value if jc.priority_level else None,
        "total_estimated_cost": float(jc.total_estimated_cost) if jc.total_estimated_cost else None,
        "total_estimated_labor_hours": float(jc.total_estimated_labor_hours) if jc.total_estimated_labor_hours else None,
        "issues": [],  # Simplified - not loading issues for list view
        "created_at": jc.created_at.isoformat() if jc.created_at else None,
        "updated_at": jc.updated_at.isoformat() if jc.updated_at else None,
        # Customer-level fields
        "level": jc.level.value if jc.level else None,
        "customer_name": jc.customer_name,
        "customer_phone": jc.customer_phone,
        "customer_type_collected": jc.customer_type_collected,
        "raw_customer_complaint": jc.raw_customer_complaint,
        "vehicle_registration_collected": jc.vehicle_registration_collected,
        "vehicle_make_collected": jc.vehicle_make_collected,
        "vehicle_model_collected": jc.vehicle_model_collected,
        "vehicle_year_collected": jc.vehicle_year_collected,
        "vehicle_mileage_collected": jc.vehicle_mileage_collected,
        "customer_feedback": jc.customer_feedback,
        "service_history_context": jc.service_history_context,
        # Dealer-level fields
        "visual_analysis": jc.visual_analysis,
        "structured_service_type": jc.structured_service_type,
        "maintenance_selections": _convert_selections_to_objects(jc.maintenance_selections, "maintenance"),
        "repair_selections": _convert_selections_to_objects(jc.repair_selections, "repair"),
        "dealer_notes": jc.dealer_notes,
        "dealer_confirmed_at": jc.dealer_confirmed_at.isoformat() if jc.dealer_confirmed_at else None,
        # Technician-level fields
        "inspection_findings": _format_inspection_findings(jc.inspection_findings),
        "parts_total": float(jc.parts_total) if jc.parts_total else None,
        "labor_total": float(jc.labor_total) if jc.labor_total else None,
        "quote_grand_total": float(jc.quote_grand_total) if jc.quote_grand_total else None,
        "technician_work_order": jc.technician_work_order,
        "estimated_cost_range": jc.estimated_cost_range,
        # Vehicle check-in fields
        "fuel_level_at_arrival": jc.fuel_level_at_arrival.value if jc.fuel_level_at_arrival else None,
        "pre_service_condition": jc.pre_service_condition,
        "expected_delivery_at": jc.expected_delivery_at.isoformat() if jc.expected_delivery_at else None,
        # Technician acknowledgement
        "technician_acknowledgement_at": jc.technician_acknowledgement_at.isoformat() if jc.technician_acknowledgement_at else None,
        # Service closure fields
        "completed_work": jc.completed_work,
        "parts_actually_used": jc.parts_actually_used,
        "old_parts_return_status": jc.old_parts_return_status,
        "test_drive_completed": jc.test_drive_completed,
        "test_drive_notes": jc.test_drive_notes,
        "warranty_type": jc.warranty_type.value if jc.warranty_type else None,
        # Delivery fields
        "actual_delivery_at": jc.actual_delivery_at.isoformat() if jc.actual_delivery_at else None,
        "delivery_acknowledged_at": jc.delivery_acknowledged_at.isoformat() if jc.delivery_acknowledged_at else None,
    }


# =============================================================================
# Schemas
# =============================================================================

class CustomerJobCardSummary(BaseModel):
    """Summary of a customer-level job card."""
    id: str
    customer_name: Optional[str]
    customer_phone: Optional[str]
    customer_type: Optional[str]
    vehicle_registration: Optional[str]
    vehicle_make: Optional[str]
    vehicle_model: Optional[str]
    raw_complaint: Optional[str]
    created_at: datetime
    status: str

    class Config:
        from_attributes = True


class DealerJobCardSummary(BaseModel):
    """Summary of a dealer-level job card."""
    id: str
    customer_name: Optional[str]
    customer_phone: Optional[str]
    vehicle_registration: Optional[str]
    vehicle_make: Optional[str]
    vehicle_model: Optional[str]
    raw_complaint: Optional[str]
    service_type: Optional[str]
    maintenance_selections: Optional[List[str]]
    repair_selections: Optional[List[str]]
    brand_checklist_id: Optional[str]
    dealer_confirmed_at: Optional[datetime]
    created_at: datetime
    status: str

    class Config:
        from_attributes = True


class TechnicianJobCardSummary(BaseModel):
    """Summary of a technician-level job card."""
    id: str
    customer_name: Optional[str]
    vehicle_registration: Optional[str]
    vehicle_make: Optional[str]
    vehicle_model: Optional[str]
    assigned_technician_id: Optional[str]
    inspection_started_at: Optional[datetime]
    inspection_completed_at: Optional[datetime]
    quote_grand_total: Optional[float]
    status: str

    class Config:
        from_attributes = True


class ProcessWithAIRequest(BaseModel):
    """Request to process customer job card with AI."""
    skip_ai: bool = Field(default=False, description="Skip AI processing for manual entry")


class ProcessWithAIResponse(BaseModel):
    """Response after AI processing."""
    job_card_id: str
    level: str
    status: str
    service_type_suggested: Optional[str]
    maintenance_selections: List[str]
    repair_selections: List[str]
    brand_checklist_id: Optional[str]
    ai_confidence: Optional[float]
    processing_time_ms: Optional[int]


class ConfirmDealerSelectionsRequest(BaseModel):
    """Request to confirm dealer selections."""
    service_type: Optional[str] = None
    maintenance_selections: Optional[List[str]] = None
    repair_selections: Optional[List[str]] = None
    checklist_selections: Optional[List[str]] = None
    other_maintenance_specify: Optional[str] = None
    other_repair_specify: Optional[str] = None
    dealer_notes: Optional[str] = None


class AssignTechnicianRequest(BaseModel):
    """Request to assign technician."""
    technician_id: str


class InspectionFindingRequest(BaseModel):
    """Single inspection finding."""
    checklist_item_id: str
    status: str = Field(..., description="ok, needs_attention, needs_replacement, not_applicable")
    reading: Optional[str] = None
    notes: Optional[str] = None
    parts: Optional[List[Dict[str, Any]]] = None
    labor_hours: Optional[float] = None
    severity: Optional[str] = Field(None, description="critical, recommended, minor")
    photos: Optional[List[str]] = None


class SubmitInspectionRequest(BaseModel):
    """Request to submit inspection findings."""
    findings: List[InspectionFindingRequest]
    additional_findings: Optional[List[Dict[str, Any]]] = None


class CompleteInspectionRequest(BaseModel):
    """Request to complete inspection and generate quote."""
    findings: List[InspectionFindingRequest]
    additional_findings: Optional[List[Dict[str, Any]]] = None
    tax_rate: float = Field(default=0.18, description="Tax rate (default 18%)")


class ApproveQuoteRequest(BaseModel):
    """Request to approve quote."""
    approved_finding_ids: List[str] = Field(..., description="IDs of approved findings")
    declined_finding_ids: Optional[List[str]] = Field(default=[], description="IDs of declined findings")
    customer_signature: Optional[str] = Field(None, description="Base64 encoded signature")


class VehicleCheckinRequest(BaseModel):
    """Request to record vehicle check-in details."""
    fuel_level: str = Field(..., description="empty, quarter, half, three_quarter, full")
    pre_service_condition: Optional[Dict[str, Any]] = Field(
        None,
        description="Pre-service condition: exterior_notes, interior_notes, body_marks[], photos[], comments",
    )
    expected_delivery_at: Optional[datetime] = Field(None, description="Promised delivery date/time")


class TechnicianAcknowledgeRequest(BaseModel):
    """Request for technician to acknowledge vehicle handover."""
    signature: str = Field(..., description="Base64 encoded technician signature")


class ServiceClosureRequest(BaseModel):
    """Request to record service closure details."""
    completed_work: List[Dict[str, Any]] = Field(
        ...,
        description="Actual work done: [{finding_id, action_done, notes}]",
    )
    parts_actually_used: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Actual parts used: [{part_name, part_number, quantity, unit_price, warranty_covered}]",
    )
    old_parts_return_status: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Old parts return: [{part_name, returned_to_customer, notes}]",
    )
    test_drive_completed: bool = Field(False, description="Was test drive done?")
    test_drive_notes: Optional[str] = None
    warranty_type: Optional[str] = Field(None, description="warranty, non_warranty, extended_warranty, goodwill")


class DeliverVehicleRequest(BaseModel):
    """Request to record vehicle delivery to customer."""
    customer_signature: str = Field(..., description="Base64 encoded customer delivery signature")


class CustomerLevelResponse(BaseModel):
    """Response for customer level job cards."""
    job_cards: List[CustomerJobCardSummary]
    total: int


class DealerLevelResponse(BaseModel):
    """Response for dealer level job cards."""
    job_cards: List[DealerJobCardSummary]
    total: int


class TechnicianLevelResponse(BaseModel):
    """Response for technician level job cards."""
    job_cards: List[TechnicianJobCardSummary]
    total: int


# =============================================================================
# Customer Level Endpoints
# =============================================================================

@router.get("/customer")
async def get_customer_level_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get all customer-originated job cards.

    Shows all job cards that started from customer submissions,
    regardless of their current processing level. This allows
    tracking the full lifecycle of customer issues.

    Returns standard JobCardListResponse format for Android compatibility.
    """
    from app.schemas.job_card import JobCardResponse, JobCardListResponse

    # Show all job cards that have customer data (originated from customer)
    # This includes jobs at all levels so users can see progression
    result = await db.execute(
        select(JobCard)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(
            # Has customer complaint data (originated from customer conversation)
            or_(
                JobCard.raw_customer_complaint != None,
                JobCard.customer_name != None,
                JobCard.level == JobCardLevel.CUSTOMER,
            )
        )
        .options(selectinload(JobCard.vehicle))
        .order_by(JobCard.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    job_cards = list(result.scalars().all())

    # Convert to dict format for serialization
    items = [_job_card_to_response(jc) for jc in job_cards]

    return {
        "items": items,
        "total": len(items),
        "page": page,
        "page_size": page_size
    }


@router.get("/customer/{job_card_id}")
async def get_customer_level_job(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get full details of a customer-level job card."""
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    vehicle = job_card.vehicle

    return {
        "id": str(job_card.id),
        "level": job_card.level.value if job_card.level else None,
        "status": job_card.status.value,
        # Customer details
        "customer": {
            "name": job_card.customer_name,
            "phone": job_card.customer_phone,
            "type": job_card.customer_type_collected,
        },
        # Vehicle details
        "vehicle": {
            "id": str(vehicle.id) if vehicle else None,
            "registration": job_card.vehicle_registration_collected or (vehicle.registration_number if vehicle else None),
            "make": job_card.vehicle_make_collected or (vehicle.make if vehicle else None),
            "model": job_card.vehicle_model_collected or (vehicle.model if vehicle else None),
            "year": job_card.vehicle_year_collected or (vehicle.year if vehicle else None),
            "mileage": job_card.vehicle_mileage_collected,
        },
        # Problem
        "raw_customer_complaint": job_card.raw_customer_complaint,
        "customer_feedback": job_card.customer_feedback,
        # Service history
        "service_history_context": job_card.service_history_context,
        # Timestamps
        "customer_arrived_at": job_card.customer_arrived_at.isoformat() if job_card.customer_arrived_at else None,
        "conversation_completed_at": job_card.conversation_completed_at.isoformat() if job_card.conversation_completed_at else None,
        "created_at": job_card.created_at.isoformat(),
    }


# =============================================================================
# Process with AI Endpoint
# =============================================================================

@router.post("/{job_card_id}/process-with-ai")
async def process_with_ai(
    job_card_id: UUID,
    request: ProcessWithAIRequest = Body(default=ProcessWithAIRequest()),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Process a customer-level job card with AI to create dealer-level.

    This is triggered when the dealer clicks "Process with AI" button.
    The AI will:
    1. Analyze the raw customer complaint
    2. Auto-select maintenance/repair checkboxes
    3. Suggest service type based on history
    4. Load appropriate brand checklist

    Returns standard JobCardResponse format for Android compatibility.
    """
    try:
        dealer_service = DealerJobCardService(db)
        job_card = await dealer_service.process_customer_to_dealer(
            job_card_id=job_card_id,
            skip_ai=request.skip_ai,
        )

        # Reload with vehicle relationship for full response
        result = await db.execute(
            select(JobCard)
            .where(JobCard.id == job_card.id)
            .options(selectinload(JobCard.vehicle))
        )
        job_card = result.scalar_one()

        return _job_card_to_response(job_card)
    except ValueError as e:
        raise HTTPException(400, str(e))


# =============================================================================
# Dealer Level Endpoints
# =============================================================================

@router.get("/dealer")
async def get_dealer_level_jobs(
    status: Optional[str] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get dealer-level job cards.

    Shows all job cards that have been AI-processed (reached dealer level or beyond),
    allowing tracking of the full lifecycle from dealer perspective.
    Returns standard JobCardListResponse format for Android compatibility.
    """
    query = (
        select(JobCard)
        .where(JobCard.tenant_id == current_user.tenant_id)
        # Show all jobs that have dealer-level data (AI processed)
        .where(
            or_(
                JobCard.level == JobCardLevel.DEALER,
                JobCard.level == JobCardLevel.TECHNICIAN,
                JobCard.structured_service_type != None,
                JobCard.dealer_confirmed_at != None,
            )
        )
        .options(selectinload(JobCard.vehicle))
    )

    if status:
        query = query.where(JobCard.status == JobCardStatus(status))

    query = query.order_by(JobCard.created_at.desc()).offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    job_cards = list(result.scalars().all())

    items = [_job_card_to_response(jc) for jc in job_cards]

    return {
        "items": items,
        "total": len(items),
        "page": page,
        "page_size": page_size
    }


@router.get("/dealer/{job_card_id}")
async def get_dealer_level_job(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get full details of a dealer-level job card with all selections."""
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    vehicle = job_card.vehicle

    return {
        "id": str(job_card.id),
        "level": job_card.level.value if job_card.level else None,
        "status": job_card.status.value,
        # Customer details
        "customer": {
            "name": job_card.customer_name,
            "phone": job_card.customer_phone,
            "type": job_card.customer_type_collected,
        },
        # Vehicle details
        "vehicle": {
            "id": str(vehicle.id) if vehicle else None,
            "registration": job_card.vehicle_registration_collected or (vehicle.registration_number if vehicle else None),
            "make": job_card.vehicle_make_collected or (vehicle.make if vehicle else None),
            "model": job_card.vehicle_model_collected or (vehicle.model if vehicle else None),
            "year": job_card.vehicle_year_collected or (vehicle.year if vehicle else None),
            "mileage": job_card.vehicle_mileage_collected,
        },
        # Customer level data
        "raw_customer_complaint": job_card.raw_customer_complaint,
        "customer_feedback": job_card.customer_feedback,
        "service_history_context": job_card.service_history_context,
        # Dealer level data - Structured selections
        "structured_service_type": job_card.structured_service_type,
        "service_type_ai_suggested": job_card.service_type_ai_suggested,
        "service_type_ai_confidence": job_card.service_type_ai_confidence,
        "maintenance_selections": _convert_selections_to_objects(job_card.maintenance_selections, "maintenance") or [],
        "other_maintenance_specify": job_card.other_maintenance_specify,
        "repair_selections": _convert_selections_to_objects(job_card.repair_selections, "repair") or [],
        "other_repair_specify": job_card.other_repair_specify,
        "brand_checklist_id": job_card.brand_checklist_id,
        "checklist_selections": job_card.checklist_selections or [],
        "ai_selections_metadata": job_card.ai_selections_metadata,
        # Confirmation
        "dealer_confirmed_at": job_card.dealer_confirmed_at.isoformat() if job_card.dealer_confirmed_at else None,
        "dealer_confirmed_by_id": str(job_card.dealer_confirmed_by_id) if job_card.dealer_confirmed_by_id else None,
        # Timestamps
        "created_at": job_card.created_at.isoformat(),
    }


@router.post("/dealer/{job_card_id}/confirm")
async def confirm_dealer_selections(
    job_card_id: UUID,
    request: ConfirmDealerSelectionsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Confirm dealer's selections and move to ready for inspection.

    The dealer may have adjusted the AI's suggestions.
    """
    try:
        dealer_service = DealerJobCardService(db)
        job_card = await dealer_service.confirm_dealer_selections(
            job_card_id=job_card_id,
            confirmed_by_user_id=current_user.id,
            service_type=request.service_type,
            maintenance_selections=request.maintenance_selections,
            repair_selections=request.repair_selections,
            checklist_selections=request.checklist_selections,
            other_maintenance_specify=request.other_maintenance_specify,
            other_repair_specify=request.other_repair_specify,
            dealer_notes=request.dealer_notes,
        )

        # Return full job card response
        return _job_card_to_response(job_card)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/dealer/{job_card_id}/assign-technician")
async def assign_technician(
    job_card_id: UUID,
    request: AssignTechnicianRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """Assign a technician to the job card and start inspection."""
    try:
        dealer_service = DealerJobCardService(db)
        job_card = await dealer_service.assign_technician(
            job_card_id=job_card_id,
            technician_id=UUID(request.technician_id),
        )

        # Reload with vehicle for full response
        result = await db.execute(
            select(JobCard)
            .where(JobCard.id == job_card.id)
            .options(selectinload(JobCard.vehicle))
        )
        job_card = result.scalar_one()

        return _job_card_to_response(job_card)
    except ValueError as e:
        raise HTTPException(400, str(e))


# =============================================================================
# Technician Level Endpoints (Inspection)
# =============================================================================

@router.get("/technician")
async def get_technician_level_jobs(
    status: Optional[str] = Query(None, description="Filter by status"),
    technician_id: Optional[UUID] = Query(None, description="Filter by technician"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get technician-level job cards.

    These are job cards with assigned technicians, in inspection or quote ready.
    Returns standard JobCardListResponse format for Android compatibility.
    """
    query = (
        select(JobCard)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.level == JobCardLevel.TECHNICIAN)
        .options(selectinload(JobCard.vehicle))
    )

    if status:
        query = query.where(JobCard.status == JobCardStatus(status))
    else:
        query = query.where(JobCard.status.in_([
            JobCardStatus.INSPECTION_IN_PROGRESS,
            JobCardStatus.QUOTE_READY,
            JobCardStatus.AWAITING_APPROVAL,
        ]))

    if technician_id:
        query = query.where(JobCard.assigned_technician_id == technician_id)

    query = query.order_by(JobCard.created_at.desc()).offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    job_cards = list(result.scalars().all())

    items = [_job_card_to_response(jc) for jc in job_cards]

    return {
        "items": items,
        "total": len(items),
        "page": page,
        "page_size": page_size
    }


@router.get("/technician/{job_card_id}")
async def get_technician_level_job(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get full details of a technician-level job card with inspection findings."""
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    vehicle = job_card.vehicle

    return {
        "id": str(job_card.id),
        "level": job_card.level.value if job_card.level else None,
        "status": job_card.status.value,
        # Customer details
        "customer": {
            "name": job_card.customer_name,
            "phone": job_card.customer_phone,
        },
        # Vehicle details
        "vehicle": {
            "id": str(vehicle.id) if vehicle else None,
            "registration": job_card.vehicle_registration_collected or (vehicle.registration_number if vehicle else None),
            "make": job_card.vehicle_make_collected or (vehicle.make if vehicle else None),
            "model": job_card.vehicle_model_collected or (vehicle.model if vehicle else None),
            "mileage": job_card.vehicle_mileage_collected,
        },
        # Customer complaint (for reference)
        "raw_customer_complaint": job_card.raw_customer_complaint,
        # Dealer selections (for checklist)
        "structured_service_type": job_card.structured_service_type,
        "maintenance_selections": _convert_selections_to_objects(job_card.maintenance_selections, "maintenance") or [],
        "repair_selections": _convert_selections_to_objects(job_card.repair_selections, "repair") or [],
        "brand_checklist_id": job_card.brand_checklist_id,
        "checklist_selections": job_card.checklist_selections or [],
        # Technician data
        "assigned_technician_id": str(job_card.assigned_technician_id) if job_card.assigned_technician_id else None,
        "inspection_started_at": job_card.inspection_started_at.isoformat() if job_card.inspection_started_at else None,
        "inspection_completed_at": job_card.inspection_completed_at.isoformat() if job_card.inspection_completed_at else None,
        "inspection_findings": job_card.inspection_findings or [],
        "additional_findings": job_card.additional_findings or [],
        # Quote
        "parts_total": float(job_card.parts_total) if job_card.parts_total else None,
        "labor_total": float(job_card.labor_total) if job_card.labor_total else None,
        "tax_amount": float(job_card.tax_amount) if job_card.tax_amount else None,
        "quote_grand_total": float(job_card.quote_grand_total) if job_card.quote_grand_total else None,
        "quote_generated_at": job_card.quote_generated_at.isoformat() if job_card.quote_generated_at else None,
        "quote_sent_at": job_card.quote_sent_at.isoformat() if job_card.quote_sent_at else None,
    }


class DiagnosisRequest(BaseModel):
    """Request for AI-assisted diagnosis."""
    observations: str = Field(..., description="Technician's observations during inspection")
    symptoms: Optional[List[str]] = Field(default=None, description="List of symptoms observed")


class DiagnosisResponse(BaseModel):
    """AI diagnosis response."""
    possible_causes: List[str]
    recommended_actions: List[str]
    suggested_parts: List[str]
    estimated_labor_hours: Optional[float]
    severity: str
    confidence: float


@router.post("/technician/{job_card_id}/diagnose", response_model=DiagnosisResponse)
async def get_ai_diagnosis(
    job_card_id: UUID,
    request: DiagnosisRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get AI-assisted diagnosis based on technician observations.

    The LLM analyzes:
    - Customer's original complaint
    - Dealer notes and analysis
    - Technician's current observations
    - Vehicle information

    Returns possible causes, recommended actions, and suggested parts.
    """
    # Load job card
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Build context for LLM
    vehicle_info = f"{job_card.vehicle_make_collected or ''} {job_card.vehicle_model_collected or ''}".strip()
    customer_complaint = job_card.raw_customer_complaint or ""
    dealer_notes = job_card.dealer_notes or ""
    technician_observations = request.observations

    # Call LLM for diagnosis (using same service as AI selection)
    try:
        from app.services.ai_selection_service import AISelectionService
        ai_service = AISelectionService(db)

        # Build diagnosis prompt
        prompt = f"""You are an expert automotive technician at an Indian service center. Analyze the following information and provide a diagnosis for a {vehicle_info} vehicle.

Vehicle: {vehicle_info}
Mileage: {job_card.vehicle_mileage_collected or 'Unknown'} km

Customer Complaint (may be in Hindi/Hinglish):
{customer_complaint}

Dealer Notes:
{dealer_notes}

Technician Observations:
{technician_observations}

Based on this information, provide a detailed diagnosis specific to {vehicle_info or 'this vehicle'}:
1. List possible root causes (most likely first) - be specific to the vehicle make/model
2. Recommended repair actions with specific procedures
3. Actual parts that may need replacement (use real part names for {vehicle_info})
4. Realistic estimated labor hours based on workshop time for each repair
5. Severity level based on safety impact and urgency

Respond in JSON format:
{{
    "possible_causes": ["specific cause for this vehicle and symptoms"],
    "recommended_actions": ["specific action with procedure details"],
    "suggested_parts": ["real part name for {vehicle_info}"],
    "estimated_labor_hours": <realistic total hours>,
    "severity": "critical/high/medium/low",
    "confidence": <0.0 to 1.0 based on how well symptoms match diagnosis>
}}

Only return valid JSON, nothing else."""

        # Try to get LLM response
        diagnosis_result = await ai_service._call_llm_for_diagnosis(prompt)

        if diagnosis_result:
            return DiagnosisResponse(**diagnosis_result)

    except Exception as e:
        import logging
        logging.error(f"AI diagnosis failed: {e}")

    # Fallback: Generate rule-based diagnosis
    diagnosis = _generate_rule_based_diagnosis(
        customer_complaint,
        technician_observations,
        vehicle_info
    )

    return DiagnosisResponse(**diagnosis)


# ─────────────────────────────────────────────────────────────────────────────
# TECHNICIAN WORK ORDER (LLM-Generated)
# ─────────────────────────────────────────────────────────────────────────────


@router.post("/technician/{job_card_id}/work-order")
async def generate_work_order(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate a comprehensive LLM-powered work order for the technician.

    Returns customer info, problem summary, root cause analysis,
    action items with parts/time, step-by-step repair instructions,
    and safety notes.

    Results are cached in the job card so subsequent calls return
    the cached version.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Return cached work order if available
    if job_card.technician_work_order:
        return job_card.technician_work_order

    # Build customer info from available data
    vehicle = job_card.vehicle
    vehicle_str = ""
    registration = job_card.vehicle_registration_collected or (vehicle.registration_no if vehicle else "")
    make = job_card.vehicle_make_collected or (vehicle.make if vehicle else "")
    model = job_card.vehicle_model_collected or (vehicle.model if vehicle else "")
    if make or model:
        vehicle_str = f"{make} {model}".strip()
    if registration:
        vehicle_str = f"{vehicle_str} - {registration}".strip(" -")

    mileage = job_card.vehicle_mileage_collected
    mileage_str = f"{mileage} km" if mileage else "Not provided"

    customer_info = {
        "name": job_card.customer_name or (vehicle.customer_name if vehicle else "Customer"),
        "phone": job_card.customer_phone or (vehicle.customer_phone if vehicle else ""),
        "vehicle": vehicle_str or "Not specified",
        "mileage": mileage_str,
    }

    # Gather all context for LLM
    raw_complaint = job_card.raw_customer_complaint or job_card.text_input or ""
    ai_summary = job_card.ai_summary or ""
    dealer_notes = job_card.dealer_notes or ""
    service_type = job_card.structured_service_type or ""

    # Maintenance & repair selections
    maintenance_items = []
    if job_card.maintenance_selections:
        for sel in job_card.maintenance_selections:
            if isinstance(sel, dict) and sel.get("selected"):
                maintenance_items.append(sel.get("item_name", sel.get("id", "")))
    repair_items = []
    if job_card.repair_selections:
        for sel in job_card.repair_selections:
            if isinstance(sel, dict) and sel.get("selected"):
                repair_items.append(sel.get("item_name", sel.get("id", "")))

    # VLM analysis context
    vlm_context = ""
    if job_card.visual_analysis:
        va = job_card.visual_analysis
        if va.get("damage_descriptions"):
            damages = [d.get("description", "") for d in va["damage_descriptions"] if isinstance(d, dict)]
            if damages:
                vlm_context += f"Visible damage: {'; '.join(damages)}\n"
        if va.get("safety_concerns"):
            vlm_context += f"Safety concerns: {', '.join(va['safety_concerns'])}\n"
        if va.get("overall_condition"):
            vlm_context += f"Overall condition: {va['overall_condition']}\n"

    # Build LLM prompt
    prompt = f"""You are an expert automotive technician and service advisor at an Indian service center. Generate a comprehensive work order for a technician based on the following information.

VEHICLE: {make} {model} ({registration})
MILEAGE: {mileage_str}
SERVICE TYPE: {service_type}

CUSTOMER'S COMPLAINT (may be in Hindi/Hinglish):
"{raw_complaint}"

AI ANALYSIS SUMMARY:
{ai_summary}

DEALER NOTES:
{dealer_notes}

SELECTED MAINTENANCE ITEMS: {', '.join(maintenance_items) if maintenance_items else 'None'}
SELECTED REPAIR ITEMS: {', '.join(repair_items) if repair_items else 'None'}

{f'VISUAL INSPECTION: {vlm_context}' if vlm_context else ''}

Generate a complete technician work order as JSON with this exact structure:
{{
    "problem_summary": "Clear 2-3 sentence summary of the problem in simple English",
    "root_cause_analysis": [
        {{
            "cause": "specific root cause",
            "confidence": "high/medium/low",
            "explanation": "why this is likely the cause, explained simply"
        }}
    ],
    "action_items": [
        {{
            "task": "what needs to be done",
            "priority": "critical/high/medium/low",
            "parts_needed": [
                {{"name": "Actual part name for {make} {model}", "estimated_price_inr": <realistic INR price for this specific part>, "quantity": 1}}
            ],
            "estimated_labor_hours": <realistic hours for this task>,
            "estimated_time": "human readable time estimate"
        }}
    ],
    "repair_instructions": [
        {{
            "step": 1,
            "title": "short title",
            "details": "detailed step-by-step instructions for the technician"
        }}
    ],
    "estimated_total_time": "total time estimate for all tasks combined",
    "safety_notes": ["specific safety warning relevant to the actual repair work"],
    "cost_estimate": {{
        "parts_total_inr": <sum of all parts price x quantity from action_items>,
        "labor_hours": <sum of estimated_labor_hours from all action_items>,
        "labor_rate_per_hour_inr": 500,
        "labor_total_inr": <labor_hours x 500>,
        "subtotal_inr": <parts_total_inr + labor_total_inr>,
        "gst_percent": 18,
        "gst_amount_inr": <subtotal_inr x 0.18>,
        "grand_total_inr": <subtotal_inr + gst_amount_inr>
    }}
}}

Rules:
- Translate Hindi/Hinglish to English
- Be specific and practical - this is for a real technician working on a {make} {model}
- Include actual torque values, measurements, and specifications where relevant for this vehicle
- List parts with real names a technician would recognize for {make} {model}
- For parts_needed, research and provide realistic estimated prices in INR based on typical Indian market rates for {make} {model} parts. Do NOT use placeholder or round numbers - estimate actual market prices (e.g., OEM brake pads for Maruti Swift might be Rs. 1800-2200, while for Hyundai Creta it could be Rs. 2500-3500)
- Each action_item must have realistic estimated_labor_hours based on actual workshop time for that task
- cost_estimate fields must be mathematically consistent: parts_total = sum of all parts, labor_total = labor_hours x 500, subtotal = parts + labor, gst = subtotal x 0.18, grand_total = subtotal + gst
- Safety notes should highlight genuine risks specific to the repair being performed
- All INR values must be numbers (not strings)
- Only return valid JSON, nothing else"""

    try:
        from app.services.llm_factory import get_llm_service
        llm_service = get_llm_service()

        response = await llm_service.chat_completion_async(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2500,
            temperature=0.3,
        )

        import json as json_mod
        import re

        response_text = response.get("content", "").strip()

        work_order = None
        # Try direct JSON parse
        if response_text.startswith("{"):
            try:
                work_order = json_mod.loads(response_text)
            except json_mod.JSONDecodeError:
                pass

        # Try to extract JSON from response
        if not work_order:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                try:
                    work_order = json_mod.loads(json_match.group())
                except json_mod.JSONDecodeError:
                    pass

        if work_order:
            # Add customer info (not LLM-generated)
            work_order["customer_info"] = customer_info

            # Cache in database
            job_card.technician_work_order = work_order
            await db.commit()

            return work_order

    except Exception as e:
        import logging
        logging.error(f"Work order generation failed: {e}")

    # Fallback: build work order from existing data without LLM
    fallback_work_order = _build_fallback_work_order(
        customer_info=customer_info,
        raw_complaint=raw_complaint,
        ai_summary=ai_summary,
        maintenance_items=maintenance_items,
        repair_items=repair_items,
    )

    # Cache fallback too
    job_card.technician_work_order = fallback_work_order
    await db.commit()

    return fallback_work_order


@router.post("/technician/{job_card_id}/guided-steps")
async def generate_guided_steps(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate detailed guided repair steps with AI-generated illustrations.

    Expands work order action items into step-by-step instructions,
    generates an illustration for each step using Gemini Image API,
    and caches the result.

    Requires work order to exist first (call /work-order endpoint before this).
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Return cached guided steps if available
    if job_card.guided_repair_steps:
        return job_card.guided_repair_steps

    # Work order must exist first
    if not job_card.technician_work_order:
        raise HTTPException(
            400,
            "Work order must be generated first. Call /work-order endpoint before guided steps.",
        )

    work_order = job_card.technician_work_order

    # Build vehicle context string
    vehicle = job_card.vehicle
    make = job_card.vehicle_make_collected or (vehicle.make if vehicle else "")
    model_name = job_card.vehicle_model_collected or (vehicle.model if vehicle else "")
    registration = job_card.vehicle_registration_collected or (
        vehicle.registration_no if vehicle else ""
    )
    year = job_card.vehicle_year_collected or (vehicle.year if vehicle else "")
    mileage = job_card.vehicle_mileage_collected or ""

    vehicle_context = f"{make} {model_name}".strip()
    if year:
        vehicle_context = f"{year} {vehicle_context}"
    if registration:
        vehicle_context += f" ({registration})"

    vehicle_display = vehicle_context
    if mileage:
        vehicle_display += f", {mileage} km"

    # Extract action items from work order
    action_items = work_order.get("action_items", [])
    if not action_items:
        raise HTTPException(400, "Work order has no action items to expand into guided steps.")

    import json as json_mod
    import re

    # Call LLM to expand action items into detailed steps
    action_items_json = json_mod.dumps(action_items, indent=2)

    prompt = f"""You are an expert automotive technician. Expand these work order action items into detailed step-by-step repair instructions for a technician.

VEHICLE: {vehicle_context}
MILEAGE: {mileage} km

ACTION ITEMS:
{action_items_json}

For EACH action item, generate 3-6 detailed steps. Each step must have:
- step_number: integer (global, sequential across all action items, starting from 1)
- action_item_index: integer (0-based index of which action item this belongs to)
- title: short title (e.g. "Loosen lug nuts")
- instruction: detailed instruction (1-3 sentences, specific to {make} {model_name})
- tool_required: specific tool needed (e.g. "17mm lug wrench"), or null if no tool
- safety_warning: safety note if applicable, or null
- estimated_minutes: integer estimate
- photo_required: boolean (true for critical checkpoints like before/after comparisons)
- image_prompt: a detailed prompt to generate a technical illustration for this step. Describe what the illustration should show - the tool being used, the specific part being worked on, the angle/view. Be specific to {make} {model_name}. Example: "Close-up technical illustration of a mechanic's hands using a 14mm socket wrench to remove brake caliper mounting bolts on a Maruti Swift front disc brake assembly. Show the caliper, rotor, and bolt locations clearly."

Return ONLY a JSON array of step objects. No other text."""

    steps = []
    try:
        from app.services.llm_factory import get_llm_service

        llm_service = get_llm_service()
        response = await llm_service.chat_completion_async(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=4096,
            temperature=0.3,
        )

        response_text = response.get("content", "").strip()

        # Parse JSON array from response
        parsed = None
        if response_text.startswith("["):
            try:
                parsed = json_mod.loads(response_text)
            except json_mod.JSONDecodeError:
                pass

        if not parsed:
            json_match = re.search(r'\[[\s\S]*\]', response_text)
            if json_match:
                try:
                    parsed = json_mod.loads(json_match.group())
                except json_mod.JSONDecodeError:
                    pass

        if parsed and isinstance(parsed, list):
            steps = parsed

    except Exception as e:
        import logging
        logging.error(f"Guided steps LLM generation failed: {e}")

    # Fallback: generate basic steps from repair_instructions if LLM fails
    if not steps:
        repair_instructions = work_order.get("repair_instructions", [])
        for i, instr in enumerate(repair_instructions):
            steps.append({
                "step_number": i + 1,
                "action_item_index": 0,
                "title": instr.get("title", f"Step {i + 1}"),
                "instruction": instr.get("details", ""),
                "tool_required": None,
                "safety_warning": None,
                "estimated_minutes": 5,
                "photo_required": False,
                "image_prompt": None,
            })

    if not steps:
        raise HTTPException(500, "Failed to generate guided repair steps.")

    # Generate images for each step using Gemini (parallel via asyncio.gather)
    import asyncio
    from app.services.image_generation_service import ImageGenerationService
    from app.services.minio_service import get_minio_service

    image_service = ImageGenerationService()
    minio_service = get_minio_service()

    total_estimated_minutes = 0

    # Pre-process: add action item titles and calculate total time
    for step in steps:
        total_estimated_minutes += step.get("estimated_minutes", 0)
        action_idx = step.get("action_item_index", 0)
        if action_idx < len(action_items):
            step["action_item_title"] = action_items[action_idx].get("task", "")
        else:
            step["action_item_title"] = ""

    # Parallel image generation for all steps at once
    async def generate_and_store_image(step: dict) -> Optional[str]:
        """Generate image for a single step and store in MinIO. Returns URL or None."""
        step_num = step.get("step_number", 0)
        if not image_service.is_available:
            return None
        image_prompt = image_service.build_step_prompt(step, vehicle_context)
        try:
            image_bytes = await image_service.generate_step_image(
                prompt=image_prompt,
                step_id=f"{job_card_id}_step_{step_num}",
            )
            if image_bytes:
                return await minio_service.store_guided_step_image(
                    job_card_id=str(job_card_id),
                    step_number=step_num,
                    image_bytes=image_bytes,
                )
        except Exception as img_err:
            import logging
            logging.warning(f"Image generation failed for step {step_num}: {img_err}")
        return None

    # Check how many images we can generate within rate limit
    remaining_quota = await image_service.get_remaining_quota()
    steps_needing_images = len(steps)

    if remaining_quota < steps_needing_images:
        import logging
        logging.warning(
            f"Gemini rate limit: {remaining_quota} remaining, need {steps_needing_images}. "
            f"Generating images for first {remaining_quota} steps only."
        )

    # Fire all image generation tasks in parallel with asyncio.gather
    image_tasks = [generate_and_store_image(step) for step in steps]
    image_urls = await asyncio.gather(*image_tasks, return_exceptions=True)

    # Assign image URLs back to steps
    for step, image_result in zip(steps, image_urls):
        if isinstance(image_result, Exception):
            import logging
            logging.warning(f"Image task exception for step {step.get('step_number')}: {image_result}")
            step["image_url"] = None
        else:
            step["image_url"] = image_result
        # Remove the image_prompt from response (internal use only)
        step.pop("image_prompt", None)

    # Build final response
    guided_data = {
        "job_card_id": str(job_card_id),
        "vehicle": vehicle_display,
        "total_steps": len(steps),
        "total_estimated_minutes": total_estimated_minutes,
        "steps": steps,
    }

    # Cache in database
    job_card.guided_repair_steps = guided_data
    await db.commit()

    return guided_data


def _build_fallback_work_order(
    customer_info: dict,
    raw_complaint: str,
    ai_summary: str,
    maintenance_items: list,
    repair_items: list,
) -> dict:
    """Build a basic work order when LLM is unavailable."""
    action_items = []
    total_labor_hours = 0.0
    for item in maintenance_items:
        action_items.append({
            "task": f"Perform maintenance: {item}",
            "priority": "medium",
            "parts_needed": [],
            "estimated_labor_hours": 0.5,
            "estimated_time": "30 mins",
        })
        total_labor_hours += 0.5
    for item in repair_items:
        action_items.append({
            "task": f"Diagnose and repair: {item}",
            "priority": "high",
            "parts_needed": [],
            "estimated_labor_hours": 1.0,
            "estimated_time": "1 hour",
        })
        total_labor_hours += 1.0

    if not action_items:
        action_items.append({
            "task": "Inspect vehicle based on customer complaint",
            "priority": "medium",
            "parts_needed": [],
            "estimated_labor_hours": 1.0,
            "estimated_time": "1 hour",
        })
        total_labor_hours = 1.0

    # Build basic cost estimate
    labor_rate = 500
    labor_total = int(total_labor_hours * labor_rate)
    subtotal = labor_total  # No parts in fallback
    gst_amount = int(subtotal * 0.18)
    grand_total = subtotal + gst_amount

    return {
        "customer_info": customer_info,
        "problem_summary": ai_summary or raw_complaint[:300] or "Customer complaint received - see details",
        "root_cause_analysis": [{
            "cause": "Requires physical inspection to determine root cause",
            "confidence": "low",
            "explanation": "AI analysis unavailable - technician should perform thorough inspection",
        }],
        "action_items": action_items,
        "repair_instructions": [{
            "step": 1,
            "title": "Initial inspection",
            "details": "Perform a thorough visual and physical inspection of the vehicle focusing on the customer's complaint areas.",
        }],
        "estimated_total_time": f"{len(action_items)} hours approx",
        "safety_notes": ["Follow standard workshop safety procedures", "Use appropriate PPE"],
        "cost_estimate": {
            "parts_total_inr": 0,
            "labor_hours": total_labor_hours,
            "labor_rate_per_hour_inr": labor_rate,
            "labor_total_inr": labor_total,
            "subtotal_inr": subtotal,
            "gst_percent": 18,
            "gst_amount_inr": gst_amount,
            "grand_total_inr": grand_total,
        },
    }


def _generate_rule_based_diagnosis(
    complaint: str,
    observations: str,
    vehicle: str
) -> dict:
    """Generate diagnosis using keyword matching when LLM is unavailable."""
    combined_text = f"{complaint} {observations}".lower()

    possible_causes = []
    recommended_actions = []
    suggested_parts = []
    labor_hours = 1.0
    severity = "medium"

    # Brake issues
    if any(word in combined_text for word in ["brake", "braking", "stop", "squeal", "grinding", "pedal"]):
        possible_causes.extend([
            "Worn brake pads causing metal-to-metal contact",
            "Brake disc surface wear or scoring",
            "Brake caliper sticking or seized"
        ])
        recommended_actions.extend([
            "Inspect brake pad thickness (replace if < 3mm)",
            "Check brake disc for scoring and measure thickness",
            "Test caliper slide pins and piston operation"
        ])
        suggested_parts.extend(["Brake Pad Set", "Brake Disc (if worn)"])
        labor_hours = 2.0
        severity = "high"

    # AC issues
    elif any(word in combined_text for word in ["ac", "cooling", "air condition", "cold", "hot air"]):
        possible_causes.extend([
            "Low refrigerant level due to leak",
            "Compressor clutch not engaging",
            "Condenser fan malfunction"
        ])
        recommended_actions.extend([
            "Check refrigerant pressure with manifold gauge",
            "Test compressor clutch engagement",
            "Inspect condenser and evaporator for leaks"
        ])
        suggested_parts.extend(["AC Gas Refill", "Compressor Clutch Coil"])
        labor_hours = 1.5
        severity = "medium"

    # Engine issues
    elif any(word in combined_text for word in ["engine", "start", "crank", "misfire", "rough idle"]):
        possible_causes.extend([
            "Weak or dead battery",
            "Faulty ignition system (spark plugs/coils)",
            "Fuel delivery issue"
        ])
        recommended_actions.extend([
            "Test battery voltage and load capacity",
            "Check spark plugs and ignition coils",
            "Test fuel pressure at rail"
        ])
        suggested_parts.extend(["Battery", "Spark Plug Set", "Ignition Coil"])
        labor_hours = 1.5
        severity = "high"

    # Suspension issues
    elif any(word in combined_text for word in ["suspension", "bounce", "noise", "clunk", "steering"]):
        possible_causes.extend([
            "Worn shock absorbers",
            "Damaged suspension bushings",
            "Loose or worn tie rod ends"
        ])
        recommended_actions.extend([
            "Bounce test on each corner",
            "Inspect all bushings visually",
            "Check tie rod end play"
        ])
        suggested_parts.extend(["Shock Absorber", "Bushing Kit"])
        labor_hours = 2.5
        severity = "medium"

    # Oil/fluid issues
    elif any(word in combined_text for word in ["oil", "leak", "fluid", "smoke"]):
        possible_causes.extend([
            "Valve cover gasket leak",
            "Oil pan gasket deterioration",
            "Worn piston rings causing consumption"
        ])
        recommended_actions.extend([
            "Pressure wash and identify leak source",
            "Check oil consumption rate",
            "Inspect PCV system"
        ])
        suggested_parts.extend(["Valve Cover Gasket", "Oil Filter"])
        labor_hours = 1.0
        severity = "medium"

    # Default
    else:
        possible_causes = ["General wear and maintenance items", "Requires detailed inspection"]
        recommended_actions = ["Perform comprehensive multi-point inspection", "Document all findings"]
        suggested_parts = ["As per inspection findings"]
        labor_hours = 1.0
        severity = "low"

    return {
        "possible_causes": possible_causes[:5],  # Limit to 5
        "recommended_actions": recommended_actions[:5],
        "suggested_parts": suggested_parts[:5],
        "estimated_labor_hours": labor_hours,
        "severity": severity,
        "confidence": 0.75
    }


@router.post("/technician/{job_card_id}/submit-finding")
async def submit_inspection_finding(
    job_card_id: UUID,
    finding: InspectionFindingRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Submit a single inspection finding for a checklist item.

    Use this during the inspection process to record findings incrementally.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status != JobCardStatus.INSPECTION_IN_PROGRESS:
        raise HTTPException(400, "Job card is not in inspection")

    # Add finding to existing findings (create new list to trigger SQLAlchemy change detection)
    findings = list(job_card.inspection_findings or [])
    findings.append({
        "checklist_item_id": finding.checklist_item_id,
        "status": finding.status,
        "reading": finding.reading,
        "notes": finding.notes,
        "parts": finding.parts or [],
        "labor_hours": finding.labor_hours,
        "severity": finding.severity,
        "photos": finding.photos or [],
        "recorded_at": datetime.utcnow().isoformat(),
        "recorded_by": str(current_user.id),
    })

    job_card.inspection_findings = findings
    await db.commit()

    # Reload with vehicle for full response
    result2 = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result2.scalar_one()

    return _job_card_to_response(job_card)


@router.post("/technician/{job_card_id}/complete-inspection")
async def complete_inspection(
    job_card_id: UUID,
    request: Optional[CompleteInspectionRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Complete the inspection and generate quote.

    This finalizes all findings and calculates the quote totals.
    If no findings are provided in the request body, uses existing findings
    already stored on the job card (from incremental submit-finding calls).

    Returns standard JobCardResponse format for Android compatibility.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status != JobCardStatus.INSPECTION_IN_PROGRESS:
        raise HTTPException(400, "Job card is not in inspection")

    # Get labor rate
    from app.config import get_settings
    settings = get_settings()
    labor_rate = Decimal(str(settings.DEFAULT_LABOR_RATE_INR))

    total_parts = Decimal("0")
    total_labor_hours = Decimal("0")

    if request and request.findings:
        # Process findings from request body
        findings = []
        for f in request.findings:
            finding_data = {
                "checklist_item_id": f.checklist_item_id,
                "status": f.status,
                "reading": f.reading,
                "notes": f.notes,
                "parts": [p if isinstance(p, dict) else p for p in (f.parts or [])],
                "labor_hours": f.labor_hours,
                "severity": f.severity,
                "photos": f.photos or [],
                "recorded_at": datetime.utcnow().isoformat(),
                "recorded_by": str(current_user.id),
            }
            findings.append(finding_data)

            # Calculate totals from parts
            for part in (f.parts or []):
                if isinstance(part, dict):
                    price = Decimal(str(part.get("price", 0)))
                    qty = Decimal(str(part.get("quantity", part.get("qty", 1))))
                    total_parts += price * qty

            if f.labor_hours:
                total_labor_hours += Decimal(str(f.labor_hours))

        job_card.inspection_findings = findings
        job_card.additional_findings = request.additional_findings or []
        tax_rate = Decimal(str(request.tax_rate))
    else:
        # Use existing findings already on the job card (from incremental submits)
        existing_findings = job_card.inspection_findings or []
        for f in existing_findings:
            for part in (f.get("parts") or []):
                if isinstance(part, dict):
                    price = Decimal(str(part.get("price", 0)))
                    qty = Decimal(str(part.get("quantity", part.get("qty", 1))))
                    total_parts += price * qty
            labor = f.get("labor_hours")
            if labor:
                total_labor_hours += Decimal(str(labor))
        tax_rate = Decimal("0.18")  # Default 18% GST

    total_labor = total_labor_hours * labor_rate
    subtotal = total_parts + total_labor
    tax = subtotal * tax_rate
    grand_total = subtotal + tax

    # Update job card
    job_card.inspection_completed_at = datetime.utcnow()
    job_card.parts_total = total_parts
    job_card.labor_total = total_labor
    job_card.tax_amount = tax
    job_card.quote_grand_total = grand_total
    job_card.quote_generated_at = datetime.utcnow()
    job_card.status = JobCardStatus.QUOTE_READY

    await db.commit()
    await db.refresh(job_card)

    return _job_card_to_response(job_card)


@router.post("/technician/{job_card_id}/send-quote")
async def send_quote_to_customer(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Send the quote to customer for approval.

    This changes status to AWAITING_APPROVAL and timestamps the send.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status != JobCardStatus.QUOTE_READY:
        raise HTTPException(400, "Quote is not ready")

    job_card.quote_sent_at = datetime.utcnow()
    job_card.status = JobCardStatus.AWAITING_APPROVAL

    await db.commit()

    # Reload with vehicle for full response
    result2 = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .options(selectinload(JobCard.vehicle))
    )
    job_card = result2.scalar_one()

    return _job_card_to_response(job_card)


# =============================================================================
# Customer Approval Endpoints
# =============================================================================

@router.get("/approval/{job_card_id}/quote")
async def get_quote_for_approval(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get quote details for customer approval.

    Returns all findings with parts, labor, and severity for customer review.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in [JobCardStatus.QUOTE_READY, JobCardStatus.AWAITING_APPROVAL]:
        raise HTTPException(400, "Quote is not available")

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "customer": {
            "name": job_card.customer_name,
            "phone": job_card.customer_phone,
        },
        "vehicle": {
            "registration": job_card.vehicle_registration_collected,
            "make": job_card.vehicle_make_collected,
            "model": job_card.vehicle_model_collected,
        },
        "original_complaint": job_card.raw_customer_complaint,
        "inspection_findings": job_card.inspection_findings or [],
        "additional_findings": job_card.additional_findings or [],
        "quote": {
            "parts_total": float(job_card.parts_total) if job_card.parts_total else 0,
            "labor_total": float(job_card.labor_total) if job_card.labor_total else 0,
            "tax_amount": float(job_card.tax_amount) if job_card.tax_amount else 0,
            "grand_total": float(job_card.quote_grand_total) if job_card.quote_grand_total else 0,
        },
        "quote_generated_at": job_card.quote_generated_at.isoformat() if job_card.quote_generated_at else None,
    }


@router.post("/approval/{job_card_id}/approve")
async def approve_quote(
    job_card_id: UUID,
    request: ApproveQuoteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Approve the quote (full or partial).

    Customer can approve all findings, or select specific ones.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status != JobCardStatus.AWAITING_APPROVAL:
        raise HTTPException(400, "Quote is not awaiting approval")

    # Store approval decisions
    job_card.approved_findings = request.approved_finding_ids
    job_card.declined_findings = request.declined_finding_ids or []
    job_card.customer_signature = request.customer_signature
    job_card.customer_approval_date = datetime.utcnow()

    # Calculate approved total
    approved_total = Decimal("0")
    for finding in (job_card.inspection_findings or []):
        if finding.get("checklist_item_id") in request.approved_finding_ids:
            for part in finding.get("parts", []):
                approved_total += Decimal(str(part.get("price", 0))) * Decimal(str(part.get("qty", 1)))
            if finding.get("labor_hours"):
                from app.config import get_settings
                settings = get_settings()
                labor_rate = Decimal(str(settings.DEFAULT_LABOR_RATE_INR))
                approved_total += Decimal(str(finding["labor_hours"])) * labor_rate

    # Add tax to approved total
    if job_card.quote_grand_total and job_card.parts_total:
        # Use same tax rate
        tax_rate = (job_card.tax_amount or Decimal("0")) / (job_card.parts_total + (job_card.labor_total or Decimal("0")))
        approved_total = approved_total * (1 + tax_rate)

    job_card.approved_total = approved_total

    # Determine status based on approval
    all_approved = len(request.declined_finding_ids or []) == 0
    if all_approved:
        job_card.status = JobCardStatus.WORK_IN_PROGRESS
    else:
        job_card.status = JobCardStatus.PARTIALLY_APPROVED

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "approved_findings_count": len(request.approved_finding_ids),
        "declined_findings_count": len(request.declined_finding_ids or []),
        "approved_total": float(approved_total),
        "customer_approval_date": job_card.customer_approval_date.isoformat(),
        "message": "Quote approved" if all_approved else "Quote partially approved",
    }


@router.post("/approval/{job_card_id}/decline")
async def decline_quote(
    job_card_id: UUID,
    reason: Optional[str] = Body(None, embed=True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Decline the entire quote.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status != JobCardStatus.AWAITING_APPROVAL:
        raise HTTPException(400, "Quote is not awaiting approval")

    job_card.approved_findings = []
    job_card.declined_findings = [f.get("checklist_item_id") for f in (job_card.inspection_findings or [])]
    job_card.approved_total = Decimal("0")
    job_card.customer_approval_date = datetime.utcnow()
    job_card.status = JobCardStatus.CANCELLED

    # Store decline reason in metadata
    if reason:
        job_card.ai_selections_metadata = job_card.ai_selections_metadata or {}
        job_card.ai_selections_metadata["decline_reason"] = reason

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "message": "Quote declined",
    }


# =============================================================================
# Work Progress Endpoints
# =============================================================================

@router.post("/{job_card_id}/complete-work")
async def complete_work(
    job_card_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Mark the job card as completed after work is done.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in [JobCardStatus.WORK_IN_PROGRESS, JobCardStatus.PARTIALLY_APPROVED]:
        raise HTTPException(400, "Job card is not in work progress")

    job_card.status = JobCardStatus.WORK_COMPLETED
    job_card.approved_at = datetime.utcnow()
    job_card.approved_by_id = current_user.id

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "completed_at": job_card.approved_at.isoformat(),
        "message": "Work completed. Proceed with service closure and delivery.",
    }


# =============================================================================
# Analyze Vehicle Photos (AI Body Diagram)
# =============================================================================

@router.post("/{job_card_id}/analyze-vehicle-photos")
async def analyze_vehicle_photos(
    job_card_id: UUID,
    photos: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Upload vehicle photos for AI-powered damage detection.
    VLM analyzes photos → maps damage to body diagram coordinates →
    LLM generates condition summary.

    Returns body marks with coordinates and a condition summary.
    """
    from app.services.vlm_service import get_vlm_service
    from app.services.minio_service import get_minio_service

    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if not photos:
        raise HTTPException(400, "At least one photo is required")

    # Read photo bytes and upload to MinIO
    minio_service = get_minio_service()
    images = []
    photo_urls = []

    for i, photo in enumerate(photos):
        content = await photo.read()
        content_type = photo.content_type or "image/jpeg"

        # Upload to MinIO
        object_path = f"checkin-photos/{job_card_id}/{i}_{photo.filename}"
        try:
            url = await minio_service.upload_image(content, object_path, content_type)
            photo_urls.append(url)
        except Exception as e:
            logger.error("Failed to upload checkin photo", error=str(e), index=i)

        images.append({"content": content, "content_type": content_type})

    # Build vehicle info for VLM context
    vehicle_info = {
        "make": job_card.vehicle_make_collected or "Unknown",
        "model": job_card.vehicle_model_collected or "Unknown",
        "year": job_card.vehicle_year_collected or "Unknown",
        "mileage": job_card.vehicle_mileage_collected or "Unknown",
    }

    # Call VLM for damage detection (sync service wrapped in executor)
    import asyncio
    vlm_service = get_vlm_service()
    vlm_analysis = await asyncio.get_event_loop().run_in_executor(
        None,
        lambda: vlm_service.analyze_images(
            images=images,
            vehicle_info=vehicle_info,
            complaint_context=job_card.raw_customer_complaint,
            job_card_id=job_card.id,
        ),
    )

    # Map VLM damage descriptions to body diagram coordinates
    body_marks = resolve_marks_from_vlm(vlm_analysis)

    # Generate condition summary via LLM
    condition_summary = await generate_condition_summary(body_marks, vehicle_info)

    # Generate auto-fill notes from VLM analysis
    auto_notes = generate_notes_from_vlm(vlm_analysis)

    return {
        "job_card_id": str(job_card_id),
        "body_marks": body_marks,
        "condition_summary": condition_summary,
        "exterior_notes": auto_notes["exterior_notes"],
        "interior_notes": auto_notes["interior_notes"],
        "photo_urls": photo_urls,
        "damage_count": len(body_marks),
    }


# =============================================================================
# Vehicle Check-In Endpoint
# =============================================================================

@router.post("/{job_card_id}/vehicle-checkin")
async def vehicle_checkin(
    job_card_id: UUID,
    request: VehicleCheckinRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Record vehicle check-in details: fuel level, pre-service condition,
    expected delivery time. Called when vehicle is physically received
    at the service center.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    # Set fuel level
    try:
        job_card.fuel_level_at_arrival = FuelLevel(request.fuel_level)
    except ValueError:
        raise HTTPException(400, f"Invalid fuel level: {request.fuel_level}. Use: empty, quarter, half, three_quarter, full")

    # Set pre-service condition
    if request.pre_service_condition:
        job_card.pre_service_condition = request.pre_service_condition

    # Set expected delivery
    if request.expected_delivery_at:
        job_card.expected_delivery_at = request.expected_delivery_at

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "fuel_level_at_arrival": job_card.fuel_level_at_arrival.value,
        "pre_service_condition": job_card.pre_service_condition,
        "expected_delivery_at": job_card.expected_delivery_at.isoformat() if job_card.expected_delivery_at else None,
        "message": "Vehicle check-in recorded successfully",
    }


# =============================================================================
# Technician Acknowledgement Endpoint
# =============================================================================

@router.post("/{job_card_id}/technician-acknowledge")
async def technician_acknowledge(
    job_card_id: UUID,
    request: TechnicianAcknowledgeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Record technician acknowledgement of vehicle handover.
    Digital signature confirms technician received the vehicle for inspection/work.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    job_card.technician_acknowledgement_at = datetime.utcnow()
    job_card.technician_acknowledgement_signature = request.signature

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "technician_acknowledgement_at": job_card.technician_acknowledgement_at.isoformat(),
        "message": "Technician acknowledged vehicle handover",
    }


# =============================================================================
# Service Closure Endpoint
# =============================================================================

@router.post("/{job_card_id}/service-closure")
async def service_closure(
    job_card_id: UUID,
    request: ServiceClosureRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Record service closure details after work is completed.
    Captures: completed actions, parts replaced, old parts return, test drive, warranty.
    Transitions status to READY_FOR_DELIVERY.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status not in [
        JobCardStatus.WORK_IN_PROGRESS,
        JobCardStatus.PARTIALLY_APPROVED,
        JobCardStatus.WORK_COMPLETED,
    ]:
        raise HTTPException(400, f"Cannot close service in status: {job_card.status.value}")

    # Record completed work with timestamps
    completed_work = []
    for item in request.completed_work:
        item["completed_at"] = item.get("completed_at") or datetime.utcnow().isoformat()
        item["completed_by"] = str(current_user.id)
        completed_work.append(item)
    job_card.completed_work = completed_work

    # Parts actually used
    if request.parts_actually_used:
        job_card.parts_actually_used = request.parts_actually_used

    # Old parts return status
    if request.old_parts_return_status:
        job_card.old_parts_return_status = request.old_parts_return_status

    # Test drive
    job_card.test_drive_completed = request.test_drive_completed
    if request.test_drive_notes:
        job_card.test_drive_notes = request.test_drive_notes
    if request.test_drive_completed:
        job_card.test_drive_completed_by_id = current_user.id

    # Warranty classification
    if request.warranty_type:
        try:
            job_card.warranty_type = WarrantyType(request.warranty_type)
        except ValueError:
            raise HTTPException(400, f"Invalid warranty type: {request.warranty_type}")

    # Transition to READY_FOR_DELIVERY
    job_card.status = JobCardStatus.READY_FOR_DELIVERY

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "completed_work_count": len(completed_work),
        "test_drive_completed": job_card.test_drive_completed,
        "warranty_type": job_card.warranty_type.value if job_card.warranty_type else None,
        "message": "Service closure recorded. Vehicle is ready for delivery.",
    }


# =============================================================================
# Vehicle Delivery Endpoint
# =============================================================================

@router.post("/{job_card_id}/deliver")
async def deliver_vehicle(
    job_card_id: UUID,
    request: DeliverVehicleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Record vehicle delivery to customer.
    Customer signs to acknowledge receiving the vehicle back.
    Final status: DELIVERED.
    """
    result = await db.execute(
        select(JobCard)
        .where(JobCard.id == job_card_id)
        .where(JobCard.tenant_id == current_user.tenant_id)
    )
    job_card = result.scalar_one_or_none()

    if not job_card:
        raise HTTPException(404, "Job card not found")

    if job_card.status != JobCardStatus.READY_FOR_DELIVERY:
        raise HTTPException(400, f"Vehicle is not ready for delivery. Current status: {job_card.status.value}")

    job_card.delivery_customer_signature = request.customer_signature
    job_card.actual_delivery_at = datetime.utcnow()
    job_card.delivery_acknowledged_at = datetime.utcnow()
    job_card.status = JobCardStatus.DELIVERED

    await db.commit()

    return {
        "id": str(job_card.id),
        "status": job_card.status.value,
        "actual_delivery_at": job_card.actual_delivery_at.isoformat(),
        "message": "Vehicle delivered to customer successfully",
    }


# =============================================================================
# Dashboard Stats
# =============================================================================

@router.get("/stats")
async def get_level_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get counts for each job card level/status for dashboard.
    """
    from sqlalchemy import func

    # Customer level pending
    customer_pending = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.level == JobCardLevel.CUSTOMER)
        .where(JobCard.status.in_([
            JobCardStatus.CUSTOMER_SUBMITTED,
            JobCardStatus.READY_FOR_AI,
        ]))
    )

    # Dealer level review
    dealer_review = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.level == JobCardLevel.DEALER)
        .where(JobCard.status == JobCardStatus.DEALER_REVIEW)
    )

    # Ready for inspection
    ready_for_inspection = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.status == JobCardStatus.READY_FOR_INSPECTION)
    )

    # In inspection
    in_inspection = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.status == JobCardStatus.INSPECTION_IN_PROGRESS)
    )

    # Quote ready
    quote_ready = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.status == JobCardStatus.QUOTE_READY)
    )

    # Awaiting approval
    awaiting_approval = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.status == JobCardStatus.AWAITING_APPROVAL)
    )

    # Work in progress
    work_in_progress = await db.execute(
        select(func.count(JobCard.id))
        .where(JobCard.tenant_id == current_user.tenant_id)
        .where(JobCard.status.in_([
            JobCardStatus.WORK_IN_PROGRESS,
            JobCardStatus.PARTIALLY_APPROVED,
        ]))
    )

    return {
        "customer_pending": customer_pending.scalar() or 0,
        "dealer_review": dealer_review.scalar() or 0,
        "ready_for_inspection": ready_for_inspection.scalar() or 0,
        "in_inspection": in_inspection.scalar() or 0,
        "quote_ready": quote_ready.scalar() or 0,
        "awaiting_approval": awaiting_approval.scalar() or 0,
        "work_in_progress": work_in_progress.scalar() or 0,
    }
