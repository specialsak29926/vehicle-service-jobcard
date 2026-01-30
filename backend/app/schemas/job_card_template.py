"""
Predefined Job Card Format Schema.

Defines the standard structure for vehicle service job cards
used in Indian automotive service centers.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from enum import Enum


class PriorityLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SeverityLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ServiceType(str, Enum):
    REPAIR = "repair"
    MAINTENANCE = "maintenance"
    INSPECTION = "inspection"
    BODYWORK = "bodywork"
    EMERGENCY = "emergency"


# ============== HEADER SECTION ==============

class ServiceCenterInfo(BaseModel):
    """Service center details for job card header."""

    name: str = Field(..., description="Service center name")
    address: str = Field(..., description="Full address")
    phone: str = Field(..., description="Contact phone")
    email: Optional[str] = Field(None, description="Contact email")
    gstin: Optional[str] = Field(None, description="GST number")
    logo_url: Optional[str] = Field(None, description="Logo image URL")


class CustomerInfo(BaseModel):
    """Customer details."""

    name: str = Field(..., description="Customer full name")
    phone: str = Field(..., description="Primary contact number")
    email: Optional[str] = Field(None, description="Email address")
    address: Optional[str] = Field(None, description="Customer address")


class VehicleInfo(BaseModel):
    """Vehicle details for job card."""

    registration_number: str = Field(..., description="Vehicle registration (e.g., MH12AB1234)")
    make: str = Field(..., description="Vehicle manufacturer (e.g., Maruti, Hyundai)")
    model: str = Field(..., description="Vehicle model (e.g., Swift, i20)")
    variant: Optional[str] = Field(None, description="Variant/trim level")
    year: Optional[int] = Field(None, description="Manufacturing year")
    color: Optional[str] = Field(None, description="Vehicle color")
    vin: Optional[str] = Field(None, description="Vehicle Identification Number")
    engine_number: Optional[str] = Field(None, description="Engine number")
    fuel_type: Optional[str] = Field(None, description="Petrol/Diesel/CNG/Electric")
    mileage_km: Optional[int] = Field(None, description="Odometer reading in km")


# ============== ISSUES/COMPLAINTS SECTION ==============

class PartEstimate(BaseModel):
    """Part required for repair."""

    sr_no: int = Field(..., description="Serial number")
    part_name: str = Field(..., description="Part description")
    part_number: Optional[str] = Field(None, description="OEM/aftermarket part number")
    quantity: int = Field(1, description="Quantity required")
    unit_price: Decimal = Field(..., description="Price per unit in INR")
    total_price: Decimal = Field(..., description="Total price (qty * unit_price)")
    type: str = Field("oem", description="oem/aftermarket/refurbished")
    is_approved: bool = Field(False, description="Customer approved")


class IssueItem(BaseModel):
    """Single issue/complaint in job card."""

    sr_no: int = Field(..., description="Serial number")
    category: str = Field(..., description="Issue category (Engine, Brakes, etc.)")
    complaint: str = Field(..., description="Customer complaint text")
    diagnosis: Optional[str] = Field(None, description="Technician diagnosis")
    root_cause: Optional[str] = Field(None, description="AI/Technician identified root cause")
    recommended_action: Optional[str] = Field(None, description="Recommended repair action")
    severity: SeverityLevel = Field(SeverityLevel.MEDIUM, description="Issue severity")
    labor_hours: Decimal = Field(Decimal("0"), description="Estimated labor hours")
    parts: List[PartEstimate] = Field(default_factory=list, description="Parts required")
    status: str = Field("pending", description="pending/in_progress/completed")
    technician_notes: Optional[str] = Field(None, description="Additional notes")


# ============== ESTIMATES SECTION ==============

class LaborEstimate(BaseModel):
    """Labor cost breakdown."""

    description: str = Field(..., description="Work description")
    hours: Decimal = Field(..., description="Labor hours")
    rate_per_hour: Decimal = Field(..., description="Rate per hour in INR")
    total: Decimal = Field(..., description="Total labor cost")


class EstimateSummary(BaseModel):
    """Cost estimate summary."""

    parts_total: Decimal = Field(Decimal("0"), description="Total parts cost")
    labor_total: Decimal = Field(Decimal("0"), description="Total labor cost")
    consumables: Decimal = Field(Decimal("0"), description="Oils, fluids, etc.")
    taxes_percent: Decimal = Field(Decimal("18"), description="GST percentage")
    taxes_amount: Decimal = Field(Decimal("0"), description="Tax amount")
    discount_percent: Decimal = Field(Decimal("0"), description="Discount percentage")
    discount_amount: Decimal = Field(Decimal("0"), description="Discount amount")
    grand_total: Decimal = Field(Decimal("0"), description="Final total")


# ============== CHECKLIST SECTION ==============

class ChecklistItem(BaseModel):
    """Standard checklist item."""

    sr_no: int
    category: str
    item: str
    status: str = Field("not_checked", description="ok/needs_attention/not_applicable/not_checked")
    remarks: Optional[str] = None


class InspectionChecklist(BaseModel):
    """Standard vehicle inspection checklist."""

    exterior: List[ChecklistItem] = Field(default_factory=list)
    interior: List[ChecklistItem] = Field(default_factory=list)
    under_hood: List[ChecklistItem] = Field(default_factory=list)
    under_body: List[ChecklistItem] = Field(default_factory=list)
    electrical: List[ChecklistItem] = Field(default_factory=list)
    safety: List[ChecklistItem] = Field(default_factory=list)


# ============== MAIN JOB CARD FORMAT ==============

class JobCardFormat(BaseModel):
    """
    Complete Job Card Format Schema.

    This defines the standard structure for vehicle service job cards.
    """

    # Header Information
    job_card_number: str = Field(..., description="Unique job card ID (e.g., JC-2024-00001)")
    service_center: ServiceCenterInfo
    date_in: datetime = Field(..., description="Vehicle received date/time")
    date_out: Optional[datetime] = Field(None, description="Expected/actual delivery date")
    service_type: ServiceType = Field(ServiceType.REPAIR)
    priority: PriorityLevel = Field(PriorityLevel.MEDIUM)

    # Customer & Vehicle
    customer: CustomerInfo
    vehicle: VehicleInfo

    # Service Advisor
    advisor_name: str = Field(..., description="Service advisor name")
    advisor_phone: Optional[str] = Field(None, description="Advisor contact")

    # Customer Voice (Original Complaint)
    customer_complaint: str = Field(..., description="Original complaint in customer's words")
    complaint_source: str = Field("text", description="audio/text")
    transcript: Optional[str] = Field(None, description="Audio transcript if applicable")

    # AI Summary
    ai_summary: Optional[str] = Field(None, description="AI-generated summary of issues")

    # Issues/Work Items
    issues: List[IssueItem] = Field(default_factory=list, description="List of issues to address")

    # Inspection Checklist
    checklist: Optional[InspectionChecklist] = Field(None, description="Vehicle inspection checklist")

    # Estimates
    labor_items: List[LaborEstimate] = Field(default_factory=list)
    estimate_summary: EstimateSummary = Field(default_factory=EstimateSummary)

    # Approvals
    customer_signature: Optional[str] = Field(None, description="Customer signature image/data")
    customer_approved_at: Optional[datetime] = Field(None)
    advisor_signature: Optional[str] = Field(None)
    advisor_approved_at: Optional[datetime] = Field(None)

    # Status
    status: str = Field("draft", description="draft/pending_approval/approved/in_progress/completed/delivered")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Metadata
    version: int = Field(1)
    notes: Optional[str] = Field(None, description="Additional notes")


# ============== STANDARD CATEGORIES ==============

STANDARD_CATEGORIES = [
    {
        "code": "ENG",
        "name": "Engine",
        "name_hi": "इंजन",
        "icon": "engine",
        "display_order": 1,
    },
    {
        "code": "BRK",
        "name": "Brakes",
        "name_hi": "ब्रेक",
        "icon": "brake",
        "display_order": 2,
    },
    {
        "code": "TRN",
        "name": "Transmission",
        "name_hi": "गियरबॉक्स",
        "icon": "transmission",
        "display_order": 3,
    },
    {
        "code": "SUS",
        "name": "Suspension & Steering",
        "name_hi": "सस्पेंशन और स्टीयरिंग",
        "icon": "suspension",
        "display_order": 4,
    },
    {
        "code": "ELE",
        "name": "Electrical",
        "name_hi": "इलेक्ट्रिकल",
        "icon": "electrical",
        "display_order": 5,
    },
    {
        "code": "ACC",
        "name": "AC & Cooling",
        "name_hi": "एसी और कूलिंग",
        "icon": "ac",
        "display_order": 6,
    },
    {
        "code": "BDY",
        "name": "Body & Exterior",
        "name_hi": "बॉडी",
        "icon": "body",
        "display_order": 7,
    },
    {
        "code": "TYR",
        "name": "Tyres & Wheels",
        "name_hi": "टायर और व्हील",
        "icon": "tyre",
        "display_order": 8,
    },
    {
        "code": "SRV",
        "name": "General Service",
        "name_hi": "जनरल सर्विस",
        "icon": "service",
        "display_order": 9,
    },
    {
        "code": "OTH",
        "name": "Other",
        "name_hi": "अन्य",
        "icon": "other",
        "display_order": 10,
    },
]


# ============== STANDARD CHECKLIST ITEMS ==============

STANDARD_CHECKLIST = {
    "exterior": [
        "Body dents/scratches",
        "Windshield condition",
        "Wiper blades",
        "All lights working",
        "Side mirrors",
        "Door handles/locks",
        "Fuel cap",
    ],
    "interior": [
        "Seat condition",
        "Seat belts",
        "Dashboard warning lights",
        "Horn",
        "AC vents",
        "Power windows",
        "Central locking",
        "Music system",
    ],
    "under_hood": [
        "Engine oil level",
        "Coolant level",
        "Brake fluid level",
        "Power steering fluid",
        "Washer fluid",
        "Battery condition",
        "Air filter",
        "Drive belts",
        "Hoses condition",
    ],
    "under_body": [
        "Oil leaks",
        "Exhaust system",
        "Suspension components",
        "CV joints/boots",
        "Fuel lines",
        "Brake lines",
    ],
    "electrical": [
        "Battery terminals",
        "Alternator charging",
        "Starter motor",
        "Fuses",
        "Sensors",
    ],
    "safety": [
        "Brake pad thickness",
        "Brake disc condition",
        "Tyre tread depth",
        "Tyre pressure",
        "Wheel alignment",
        "Steering play",
        "Airbag warning",
    ],
}
