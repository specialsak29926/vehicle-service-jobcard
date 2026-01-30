from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from datetime import datetime
from typing import Optional, List, Any, Dict
from decimal import Decimal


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


def _convert_selections_to_objects(selections: Optional[List], selection_type: str) -> Optional[List[Dict[str, Any]]]:
    """Convert selection string IDs to full objects."""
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
                "ai_suggested": True,
            })
        elif isinstance(item, dict):
            # Already an object, pass through
            result.append(item)

    return result if result else None

from app.schemas.vehicle import VehicleResponse
from app.schemas.category import StandardIssueResponse


class PartEstimateResponse(BaseModel):
    """Response schema for parts estimate."""

    id: UUID
    part_name: str
    part_number: Optional[str]
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    is_ai_suggested: bool
    is_approved: bool
    notes: Optional[str]

    class Config:
        from_attributes = True


class JobCardIssueCreate(BaseModel):
    raw_text: str = Field(..., min_length=1)
    normalized_text: Optional[str] = None
    standard_issue_id: Optional[UUID] = None
    category_name: Optional[str] = None
    start_time_seconds: Optional[float] = None
    end_time_seconds: Optional[float] = None


class JobCardIssueUpdate(BaseModel):
    raw_text: Optional[str] = None
    normalized_text: Optional[str] = None
    standard_issue_id: Optional[UUID] = None
    edited_text: Optional[str] = None


class JobCardIssueResponse(BaseModel):
    id: UUID
    raw_text: str
    normalized_text: Optional[str]
    start_time_seconds: Optional[float]
    end_time_seconds: Optional[float]
    standard_issue: Optional[StandardIssueResponse]
    category_name: Optional[str]
    confidence_score: Optional[float]
    is_other: bool
    is_ai_generated: bool = False
    manually_edited: bool
    edited_text: Optional[str]
    # AI Diagnosis fields
    root_cause: Optional[str] = None
    recommended_solution: Optional[str] = None
    severity: Optional[str] = None
    estimated_labor_hours: Optional[Decimal] = None
    diagnosis_confidence: Optional[float] = None
    parts_estimates: List[PartEstimateResponse] = []
    # Dealership Template fields
    subcategory_id: Optional[UUID] = None
    checklist_item_id: Optional[UUID] = None
    determined_service_type: Optional[str] = None
    free_service_eligible: Optional[bool] = None
    free_service_reason: Optional[str] = None
    match_method: Optional[str] = None
    regex_match_pattern: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class JobCardCreate(BaseModel):
    vehicle_id: UUID


class JobCardUpdate(BaseModel):
    issues: List[JobCardIssueUpdate] = []


class JobCardResponse(BaseModel):
    id: UUID
    vehicle: Optional[VehicleResponse] = None
    advisor_id: Optional[UUID] = None
    advisor_name: Optional[str] = None
    # Input fields
    input_type: str = "audio"
    text_input: Optional[str] = None
    created_by_type: str = "advisor"
    audio_file_path: Optional[str] = None
    processed_audio_path: Optional[str] = None
    audio_duration_seconds: Optional[float] = None
    transcript: Optional[str] = None
    # Media fields (images/videos)
    media_file_paths: Optional[List[Dict[str, Any]]] = None
    visual_analysis: Optional[Dict[str, Any]] = None
    # Status fields
    status: str
    version: int = 1
    reopen_count: int = 0
    reopen_reason: Optional[str] = None
    reopened_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    processing_error: Optional[str] = None
    manual_entry_required: bool = False
    # AI Diagnosis fields
    ai_summary: Optional[str] = None
    priority_level: Optional[str] = None
    total_estimated_cost: Optional[Decimal] = None
    total_estimated_labor_hours: Optional[Decimal] = None
    # Dealership Template fields
    overall_service_type: Optional[str] = None
    is_free_service: Optional[bool] = None
    free_service_reason: Optional[str] = None
    service_number: Optional[int] = None
    checklist_completed: Optional[bool] = None
    checklist_completed_at: Optional[datetime] = None
    # Issues
    issues: List[JobCardIssueResponse] = []
    created_at: datetime
    updated_at: datetime

    # =====================================================
    # 3-Tier Job Card Level Fields
    # =====================================================

    # Job Card Level
    level: Optional[str] = None  # "customer", "dealer", "technician"

    # Customer-Level Fields (Voice Conversation Extracted)
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    customer_type_collected: Optional[str] = None  # "new" or "returning"
    raw_customer_complaint: Optional[str] = None  # Exact voice transcription
    vehicle_registration_collected: Optional[str] = None
    vehicle_make_collected: Optional[str] = None
    vehicle_model_collected: Optional[str] = None
    vehicle_year_collected: Optional[int] = None
    vehicle_mileage_collected: Optional[int] = None
    customer_feedback: Optional[str] = None
    service_history_context: Optional[Dict[str, Any]] = None

    # Dealer-Level Fields (AI-Processed)
    structured_service_type: Optional[str] = None
    maintenance_selections: Optional[List[Dict[str, Any]]] = None
    repair_selections: Optional[List[Dict[str, Any]]] = None

    # Technician-Level Fields (Inspection Results)
    inspection_findings: Optional[List[Dict[str, Any]]] = None
    parts_total: Optional[float] = None
    labor_total: Optional[float] = None
    quote_grand_total: Optional[float] = None

    @field_validator('maintenance_selections', mode='before')
    @classmethod
    def convert_maintenance_selections(cls, v):
        return _convert_selections_to_objects(v, "maintenance")

    @field_validator('repair_selections', mode='before')
    @classmethod
    def convert_repair_selections(cls, v):
        return _convert_selections_to_objects(v, "repair")

    class Config:
        from_attributes = True


class JobCardListResponse(BaseModel):
    items: List[JobCardResponse]
    total: int
    page: int
    page_size: int


class JobCardHistoryResponse(BaseModel):
    id: UUID
    job_card_id: UUID
    version: int
    issues_snapshot: dict
    transcript_snapshot: Optional[str]
    action: str
    action_by_id: UUID
    action_reason: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ProcessingStatusResponse(BaseModel):
    status: str
    stage: Optional[str] = None
    message: Optional[str] = None
    progress: Optional[float] = None
    processing_started_at: Optional[datetime] = None
    processing_completed_at: Optional[datetime] = None
    error: Optional[str] = None


class ReopenRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=500)


class RejectRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=500)
