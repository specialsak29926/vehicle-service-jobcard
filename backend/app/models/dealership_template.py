"""
Dealership Job Card Template Models.

Implements standardized dealership job card structure with:
- 4 Service Types (Free, Paid, Maintenance, Repair)
- 8 Fixed Subcategories
- Checklist-based job card with Specify fields
- Vehicle service history for free/paid determination
"""

import enum
from datetime import datetime, date
from typing import Optional, List
from uuid import UUID

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    DateTime,
    Date,
    Float,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, ARRAY
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base, TimestampMixin


# =============================================================================
# Enums
# =============================================================================

class ServiceType(str, enum.Enum):
    """Primary service type classification."""
    FREE_SERVICE = "free_service"      # Covered under warranty/scheme
    PAID_SERVICE = "paid_service"      # Chargeable service
    MAINTENANCE = "maintenance"        # Routine maintenance
    REPAIR = "repair"                  # Repair work


class SubcategoryCode(str, enum.Enum):
    """Fixed subcategories per dealership standard."""
    TUNE_UP = "TUNE_UP"
    WHEEL_ALIGNMENT = "WHEEL_ALIGNMENT"
    BRAKES = "BRAKES"
    SUSPENSION = "SUSPENSION"
    BATTERY = "BATTERY"
    ENGINE_REPAIR = "ENGINE_REPAIR"
    TRANSMISSION_REPAIR = "TRANSMISSION_REPAIR"
    OTHER_REPAIRS = "OTHER_REPAIRS"


class FreeServiceEligibility(str, enum.Enum):
    """Reason for free service eligibility."""
    FIRST_SERVICE = "first_service"
    SECOND_SERVICE = "second_service"
    THIRD_SERVICE = "third_service"
    WARRANTY_COVERAGE = "warranty_coverage"
    RECALL_CAMPAIGN = "recall_campaign"
    GOODWILL = "goodwill"
    NOT_ELIGIBLE = "not_eligible"


# =============================================================================
# Models
# =============================================================================

class ServiceSubcategory(Base, TimestampMixin):
    """
    Fixed subcategories for dealership job cards.

    8 predefined subcategories:
    - Tune-Up
    - Wheel Alignment
    - Brakes
    - Suspension
    - Battery
    - Engine Repair
    - Transmission Repair
    - Other Repairs
    """
    __tablename__ = "service_subcategories"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(
        SQLEnum(SubcategoryCode, name="subcategory_code", create_type=False),
        unique=True,
        nullable=False,
    )
    name = Column(String(100), nullable=False)
    name_hi = Column(String(100), nullable=True)  # Hindi translation
    description = Column(Text, nullable=True)

    # Default service type for this subcategory
    default_service_type = Column(
        SQLEnum(ServiceType, name="service_type", create_type=False),
        nullable=False,
        default=ServiceType.PAID_SERVICE,
    )

    display_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

    # Relationships
    checklist_items = relationship(
        "SubcategoryChecklistItem",
        back_populates="subcategory",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<ServiceSubcategory {self.code}: {self.name}>"


class SubcategoryChecklistItem(Base, TimestampMixin):
    """
    Checklist items within each subcategory.

    Each item has:
    - Regex patterns for deterministic matching
    - Keywords for fallback matching
    - Mandatory flag for required items
    """
    __tablename__ = "subcategory_checklist_items"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subcategory_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("service_subcategories.id", ondelete="CASCADE"),
        nullable=False,
    )

    item_code = Column(String(50), nullable=False)  # e.g., "BRK-001"
    item_name = Column(String(255), nullable=False)  # e.g., "Brake Pad Check/Replace"
    item_name_hi = Column(String(255), nullable=True)  # Hindi translation
    description = Column(Text, nullable=True)

    display_order = Column(Integer, default=0)
    is_mandatory = Column(Boolean, default=False)  # Must be checked for this subcategory

    # Regex patterns for deterministic matching (stored as JSON array)
    regex_patterns = Column(JSONB, nullable=True)  # ["(?i)brake\\s*pad", ...]

    # Keywords for fallback matching
    keywords = Column(ARRAY(String), nullable=True)  # ["brake pad", "पैड"]

    # If true, this item always requires a "Specify" text entry
    requires_specify = Column(Boolean, default=False)

    is_active = Column(Boolean, default=True)

    # Relationships
    subcategory = relationship("ServiceSubcategory", back_populates="checklist_items")

    __table_args__ = (
        # Unique constraint on subcategory + item_code
        {"sqlite_autoincrement": True},
    )

    def __repr__(self):
        return f"<ChecklistItem {self.item_code}: {self.item_name}>"


class VehicleServiceHistory(Base, TimestampMixin):
    """
    Track service history per vehicle for free/paid determination.

    Used to determine:
    - Service number (1st, 2nd, 3rd service)
    - Free service eligibility
    - Warranty status
    """
    __tablename__ = "vehicle_service_history"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vehicle_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_card_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("job_cards.id", ondelete="SET NULL"),
        nullable=True,
    )

    service_number = Column(Integer, nullable=False)  # 1, 2, 3, 4, ...
    service_type = Column(
        SQLEnum(ServiceType, name="service_type", create_type=False),
        nullable=False,
    )
    service_date = Column(Date, nullable=False)
    mileage_at_service = Column(Integer, nullable=True)

    # Free service tracking
    is_free_service = Column(Boolean, default=False)
    free_service_reason = Column(
        SQLEnum(FreeServiceEligibility, name="free_service_eligibility", create_type=False),
        nullable=True,
    )

    # Warranty info (snapshot at time of service)
    warranty_expiry_date = Column(Date, nullable=True)

    notes = Column(Text, nullable=True)

    # Relationships
    vehicle = relationship("Vehicle", backref="service_history")
    job_card = relationship("JobCard", backref="service_history_entry")

    __table_args__ = (
        # Unique constraint: one service number per vehicle
        {"sqlite_autoincrement": True},
    )

    def __repr__(self):
        return f"<VehicleServiceHistory vehicle={self.vehicle_id} service_no={self.service_number}>"


class JobCardChecklist(Base, TimestampMixin):
    """
    Checklist instance for a specific job card.

    Links job card issues to checklist items with:
    - Match metadata (how the match was determined)
    - Specify field for custom entries
    - Status tracking
    """
    __tablename__ = "job_card_checklist"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_card_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("job_cards.id", ondelete="CASCADE"),
        nullable=False,
    )
    subcategory_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("service_subcategories.id"),
        nullable=True,
    )
    checklist_item_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("subcategory_checklist_items.id"),
        nullable=True,
    )

    # Matching metadata
    is_checked = Column(Boolean, default=False)
    matched_by = Column(String(20), nullable=True)  # 'regex', 'llm', 'keyword', 'manual'
    match_confidence = Column(Float, nullable=True)  # 0.0 - 1.0
    matched_text = Column(Text, nullable=True)  # Original text that triggered match
    matched_pattern = Column(String(255), nullable=True)  # Regex pattern that matched

    # Specify field for custom entries
    specify_text = Column(Text, nullable=True)  # When item needs additional details
    is_specify_entry = Column(Boolean, default=False)  # True if this is an "Other/Specify" entry

    # Service type override (if different from subcategory default)
    service_type_override = Column(
        SQLEnum(ServiceType, name="service_type", create_type=False),
        nullable=True,
    )

    # Status tracking
    status = Column(String(20), default="pending")  # pending, completed, skipped, na
    technician_notes = Column(Text, nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    completed_by_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
    )

    # Relationships
    job_card = relationship("JobCard", backref="checklist_entries")
    subcategory = relationship("ServiceSubcategory")
    checklist_item = relationship("SubcategoryChecklistItem")
    completed_by = relationship("User")

    def __repr__(self):
        return f"<JobCardChecklist job_card={self.job_card_id} item={self.checklist_item_id}>"
