"""
Dealership Template Schemas.

Pydantic schemas for dealership job card template system including:
- Service subcategories
- Checklist items
- Job card checklists
- Service eligibility
"""

from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


class ServiceTypeEnum(str, Enum):
    """Service type enumeration."""
    FREE_SERVICE = "free_service"
    PAID_SERVICE = "paid_service"
    MAINTENANCE = "maintenance"
    REPAIR = "repair"


class SubcategoryCodeEnum(str, Enum):
    """Subcategory code enumeration."""
    TUNE_UP = "TUNE_UP"
    WHEEL_ALIGNMENT = "WHEEL_ALIGNMENT"
    BRAKES = "BRAKES"
    SUSPENSION = "SUSPENSION"
    BATTERY = "BATTERY"
    ENGINE_REPAIR = "ENGINE_REPAIR"
    TRANSMISSION_REPAIR = "TRANSMISSION_REPAIR"
    OTHER_REPAIRS = "OTHER_REPAIRS"


class FreeServiceEligibilityEnum(str, Enum):
    """Free service eligibility enumeration."""
    FIRST_SERVICE = "first_service"
    SECOND_SERVICE = "second_service"
    THIRD_SERVICE = "third_service"
    WARRANTY_COVERAGE = "warranty_coverage"
    RECALL_CAMPAIGN = "recall_campaign"
    GOODWILL = "goodwill"
    NOT_ELIGIBLE = "not_eligible"


# =============================================================================
# Checklist Item Schemas
# =============================================================================

class ChecklistItemBase(BaseModel):
    """Base schema for checklist item."""
    item_code: str
    item_name: str
    item_name_hi: Optional[str] = None
    description: Optional[str] = None
    display_order: int = 0
    is_mandatory: bool = False
    requires_specify: bool = False
    is_active: bool = True


class ChecklistItemCreate(ChecklistItemBase):
    """Schema for creating a checklist item."""
    subcategory_id: UUID
    regex_patterns: Optional[List[str]] = None
    keywords: Optional[List[str]] = None


class ChecklistItemResponse(ChecklistItemBase):
    """Response schema for checklist item."""
    id: UUID
    subcategory_id: UUID
    regex_patterns: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    created_at: datetime

    class Config:
        from_attributes = True


# =============================================================================
# Subcategory Schemas
# =============================================================================

class SubcategoryBase(BaseModel):
    """Base schema for subcategory."""
    code: SubcategoryCodeEnum
    name: str
    name_hi: Optional[str] = None
    description: Optional[str] = None
    default_service_type: ServiceTypeEnum = ServiceTypeEnum.PAID_SERVICE
    display_order: int = 0
    is_active: bool = True


class SubcategoryCreate(SubcategoryBase):
    """Schema for creating a subcategory."""
    pass


class SubcategoryResponse(SubcategoryBase):
    """Response schema for subcategory."""
    id: UUID
    checklist_items: List[ChecklistItemResponse] = []
    created_at: datetime

    class Config:
        from_attributes = True


class SubcategoryListResponse(BaseModel):
    """Response schema for list of subcategories."""
    items: List[SubcategoryResponse]
    total: int


# =============================================================================
# Job Card Checklist Schemas
# =============================================================================

class ChecklistEntryBase(BaseModel):
    """Base schema for checklist entry."""
    is_checked: bool = False
    matched_by: Optional[str] = None
    match_confidence: Optional[float] = None
    matched_text: Optional[str] = None
    matched_pattern: Optional[str] = None
    specify_text: Optional[str] = None
    is_specify_entry: bool = False
    status: str = "pending"
    technician_notes: Optional[str] = None


class ChecklistEntryCreate(ChecklistEntryBase):
    """Schema for creating a checklist entry."""
    job_card_id: UUID
    subcategory_id: Optional[UUID] = None
    checklist_item_id: Optional[UUID] = None
    service_type_override: Optional[ServiceTypeEnum] = None


class ChecklistEntryUpdate(BaseModel):
    """Schema for updating a checklist entry."""
    is_checked: Optional[bool] = None
    specify_text: Optional[str] = None
    status: Optional[str] = None
    technician_notes: Optional[str] = None
    service_type_override: Optional[ServiceTypeEnum] = None


class ChecklistEntryCreateRequest(BaseModel):
    """Request schema for creating a checklist entry via API."""
    subcategory_code: str
    specify_text: Optional[str] = None
    checklist_item_id: Optional[UUID] = None


class ChecklistCompleteRequest(BaseModel):
    """Request schema for completing a checklist."""
    notes: Optional[str] = None


class ChecklistEntryResponse(ChecklistEntryBase):
    """Response schema for checklist entry."""
    id: UUID
    job_card_id: UUID
    subcategory_id: Optional[UUID] = None
    checklist_item_id: Optional[UUID] = None
    checklist_item: Optional[ChecklistItemResponse] = None
    service_type_override: Optional[str] = None
    completed_at: Optional[datetime] = None
    completed_by_id: Optional[UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


# =============================================================================
# Checklist Section/Result Schemas (for API responses)
# =============================================================================

class ChecklistItemEntry(BaseModel):
    """A single item in the checklist section."""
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


class ChecklistSection(BaseModel):
    """A subcategory section in the checklist."""
    code: str
    name: str
    name_hi: Optional[str] = None
    default_service_type: str = "paid_service"
    display_order: int = 0
    items: List[ChecklistItemEntry] = []
    checked_count: int = 0
    total_count: int = 0
    subcategory_id: Optional[UUID] = None


class JobCardChecklistResponse(BaseModel):
    """Complete job card checklist response."""
    job_card_id: Optional[UUID] = None
    overall_service_type: str = "paid_service"
    is_free_service: bool = False
    free_service_reason: Optional[str] = None
    service_number: int = 1
    sections: List[ChecklistSection] = []
    total_checked: int = 0
    total_items: int = 0
    free_service_count: int = 0
    paid_service_count: int = 0
    has_specify_entries: bool = False
    checklist_completed: bool = False
    checklist_completed_at: Optional[datetime] = None


# =============================================================================
# Vehicle Service History Schemas
# =============================================================================

class ServiceHistoryBase(BaseModel):
    """Base schema for service history."""
    service_number: int
    service_type: ServiceTypeEnum
    service_date: date
    mileage_at_service: Optional[int] = None
    is_free_service: bool = False
    free_service_reason: Optional[FreeServiceEligibilityEnum] = None
    warranty_expiry_date: Optional[date] = None
    notes: Optional[str] = None


class ServiceHistoryCreate(ServiceHistoryBase):
    """Schema for creating service history."""
    vehicle_id: UUID
    job_card_id: Optional[UUID] = None


class ServiceHistoryResponse(ServiceHistoryBase):
    """Response schema for service history."""
    id: UUID
    vehicle_id: UUID
    job_card_id: Optional[UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ServiceHistoryListResponse(BaseModel):
    """Response schema for list of service history."""
    items: List[ServiceHistoryResponse]
    total: int
    vehicle_id: UUID


# =============================================================================
# Service Eligibility Schema
# =============================================================================

class ServiceEligibilityResponse(BaseModel):
    """Response for service eligibility check."""
    service_type: ServiceTypeEnum
    is_free_service: bool
    free_service_reason: Optional[FreeServiceEligibilityEnum] = None
    service_number: int
    services_remaining_free: int = 0
    warranty_status: Optional[str] = None
