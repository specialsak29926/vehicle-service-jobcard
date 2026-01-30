from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional, List

from app.api.deps import get_db, get_current_user, require_write_access
from app.models.user import User
from app.schemas.vehicle import (
    VehicleCreate,
    VehicleUpdate,
    VehicleResponse,
    VehicleSearchResponse,
    VehicleListResponse,
)
from app.services.vehicle_service import VehicleService
from app.services.service_eligibility_service import ServiceEligibilityService

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


@router.get("/search", response_model=List[VehicleSearchResponse])
async def search_vehicles(
    q: str = Query(..., min_length=3, description="Search by registration, phone, or name"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Search vehicles for returning customers.
    Searches by:
    - Registration number (partial match)
    - Customer phone (exact or partial)
    - Customer name (partial match)
    """
    service = VehicleService(db)
    results = await service.search(
        tenant_id=current_user.tenant_id,
        query_str=q,
    )
    return results


@router.get("/", response_model=VehicleListResponse)
async def list_vehicles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all vehicles for the current tenant with pagination."""
    service = VehicleService(db)
    return await service.list(
        tenant_id=current_user.tenant_id,
        page=page,
        page_size=page_size,
    )


@router.post("/", response_model=VehicleResponse, status_code=201)
async def create_vehicle(
    data: VehicleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """
    Create a new vehicle record.
    If registration already exists for this tenant, returns existing vehicle
    with updated customer info.
    """
    service = VehicleService(db)
    vehicle = await service.create(
        tenant_id=current_user.tenant_id,
        data=data,
    )
    return vehicle


@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a vehicle by ID."""
    service = VehicleService(db)
    vehicle = await service.get(vehicle_id, current_user.tenant_id)
    if not vehicle:
        raise HTTPException(404, "Vehicle not found")
    return vehicle


@router.patch("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: UUID,
    data: VehicleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_write_access),
):
    """Update a vehicle's information."""
    service = VehicleService(db)
    vehicle = await service.update(
        vehicle_id=vehicle_id,
        tenant_id=current_user.tenant_id,
        data=data,
    )
    if not vehicle:
        raise HTTPException(404, "Vehicle not found")
    return vehicle


@router.get("/{vehicle_id}/history")
async def get_vehicle_service_history(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get service history for a vehicle.
    Shows all past job cards for this vehicle.
    """
    service = VehicleService(db)

    # Verify vehicle exists and belongs to tenant
    vehicle = await service.get(vehicle_id, current_user.tenant_id)
    if not vehicle:
        raise HTTPException(404, "Vehicle not found")

    history = await service.get_service_history(
        vehicle_id=vehicle_id,
        tenant_id=current_user.tenant_id,
    )

    return {
        "vehicle": vehicle,
        "job_cards": history,
    }


@router.get("/{vehicle_id}/service-records")
async def get_vehicle_service_records(
    vehicle_id: UUID,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get service records for a vehicle.

    Returns VehicleServiceHistory records which track:
    - Service number (1st service, 2nd service, etc.)
    - Service type (free or paid)
    - Free service reason (first_service, warranty, etc.)
    - Service date and mileage
    """
    vehicle_service = VehicleService(db)

    # Verify vehicle exists and belongs to tenant
    vehicle = await vehicle_service.get(vehicle_id, current_user.tenant_id)
    if not vehicle:
        raise HTTPException(404, "Vehicle not found")

    eligibility_service = ServiceEligibilityService(db)
    records = await eligibility_service.get_service_history(
        vehicle_id=vehicle_id,
        limit=limit,
        offset=offset,
    )

    total_services = await eligibility_service.get_service_count(vehicle_id)

    return {
        "vehicle_id": str(vehicle_id),
        "total_services": total_services,
        "items": [
            {
                "id": str(r.id),
                "service_number": r.service_number,
                "service_type": r.service_type.value if r.service_type else None,
                "service_date": r.service_date.isoformat() if r.service_date else None,
                "mileage_at_service": r.mileage_at_service,
                "is_free_service": r.is_free_service,
                "free_service_reason": r.free_service_reason.value if r.free_service_reason else None,
                "warranty_expiry_date": r.warranty_expiry_date.isoformat() if r.warranty_expiry_date else None,
                "job_card_id": str(r.job_card_id) if r.job_card_id else None,
                "notes": r.notes,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ],
    }


@router.get("/{vehicle_id}/service-eligibility")
async def get_vehicle_service_eligibility(
    vehicle_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Check service eligibility for a vehicle.

    Returns:
    - service_type: What the next service will be (free or paid)
    - is_free_service: Whether the next service is free
    - free_service_reason: Why it's free (first_service, etc.)
    - service_number: What number service this will be
    - services_remaining_free: How many free services remain
    - warranty_status: Active, expired, or unknown
    """
    vehicle_service = VehicleService(db)

    # Verify vehicle exists and belongs to tenant
    vehicle = await vehicle_service.get(vehicle_id, current_user.tenant_id)
    if not vehicle:
        raise HTTPException(404, "Vehicle not found")

    eligibility_service = ServiceEligibilityService(db)
    eligibility = await eligibility_service.check_eligibility(vehicle_id)

    return {
        "vehicle_id": str(vehicle_id),
        "service_type": eligibility.service_type.value,
        "is_free_service": eligibility.is_free_service,
        "free_service_reason": eligibility.free_service_reason.value if eligibility.free_service_reason else None,
        "service_number": eligibility.service_number,
        "services_remaining_free": eligibility.services_remaining_free,
        "warranty_status": eligibility.warranty_status,
    }
