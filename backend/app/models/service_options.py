"""
Service Options Models for Structured Job Cards.

Implements predefined checkbox options for:
- Maintenance categories
- Repair categories
- Brand-specific inspection checklists
"""

import enum
from typing import Optional, List
from uuid import UUID
import uuid

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    Float,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, ARRAY
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.core.database import Base, TimestampMixin


# =============================================================================
# Enums
# =============================================================================

class JobCardLevel(str, enum.Enum):
    """Job card progression level."""
    CUSTOMER = "customer"      # Level 1: Raw customer input
    DEALER = "dealer"          # Level 2: AI-processed structured selections
    TECHNICIAN = "technician"  # Level 3: Physical inspection + quote


class StructuredServiceType(str, enum.Enum):
    """Service type for structured job cards."""
    FREE_SERVICE_1 = "free_service_1"
    FREE_SERVICE_2 = "free_service_2"
    FREE_SERVICE_3 = "free_service_3"
    PAID_SERVICE = "paid_service"
    OTHER_REPAIRS = "other_repairs"


class InspectionStatus(str, enum.Enum):
    """Status for each inspection checklist item."""
    PENDING = "pending"
    OK = "ok"
    NEEDS_ATTENTION = "needs_attention"
    NEEDS_REPLACEMENT = "needs_replacement"
    NOT_APPLICABLE = "not_applicable"


class FindingSeverity(str, enum.Enum):
    """Severity level for inspection findings."""
    CRITICAL = "critical"
    RECOMMENDED = "recommended"
    MINOR = "minor"


# =============================================================================
# Maintenance Options
# =============================================================================

class MaintenanceOption(Base, TimestampMixin):
    """
    Predefined maintenance checkbox options.

    Examples: Tune-Up, Wheel Alignment, Tyre Change/Balancing
    """
    __tablename__ = "maintenance_options"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # e.g., "tune_up"
    tenant_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=True,  # NULL = system default
        index=True,
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hindi: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # For AI matching
    keywords: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    # ["tune up", "tuning", "ट्यून-अप"]

    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # If true, requires "Specify" text when selected
    requires_specify: Mapped[bool] = mapped_column(Boolean, default=False)

    def __repr__(self):
        return f"<MaintenanceOption {self.id}: {self.name}>"


# =============================================================================
# Repair Options
# =============================================================================

class RepairOption(Base, TimestampMixin):
    """
    Predefined repair checkbox options.

    Examples: Brakes, AC/Cooling, Suspension, Engine Repair
    """
    __tablename__ = "repair_options"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # e.g., "brakes"
    tenant_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=True,  # NULL = system default
        index=True,
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hindi: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # For AI matching - keywords in Hinglish
    keywords: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    # ["brake", "awaaz", "noise", "ब्रेक"]

    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # If true, requires "Specify" text when selected
    requires_specify: Mapped[bool] = mapped_column(Boolean, default=False)

    def __repr__(self):
        return f"<RepairOption {self.id}: {self.name}>"


# =============================================================================
# Brand Checklists
# =============================================================================

class BrandChecklist(Base, TimestampMixin):
    """
    Brand/model specific inspection checklists.

    Examples: Maruti Swift, Maruti Baleno, Hyundai i20
    """
    __tablename__ = "brand_checklists"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # e.g., "maruti_swift"
    tenant_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=True,  # NULL = system default
        index=True,
    )

    brand: Mapped[str] = mapped_column(String(50), nullable=False)  # "Maruti"
    model: Mapped[str | None] = mapped_column(String(50), nullable=True)  # "Swift" or NULL for all models

    name: Mapped[str] = mapped_column(String(100), nullable=False)  # "Maruti Swift Checklist"
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)  # Fallback checklist

    # Relationships
    items: Mapped[List["BrandChecklistItem"]] = relationship(
        "BrandChecklistItem",
        back_populates="checklist",
        cascade="all, delete-orphan",
        order_by="BrandChecklistItem.display_order",
    )

    def __repr__(self):
        return f"<BrandChecklist {self.id}: {self.brand} {self.model or 'Generic'}>"


class BrandChecklistItem(Base, TimestampMixin):
    """
    Individual checklist items for a brand.

    Each item belongs to a category (brakes, ac, engine, etc.)
    and has a specific inspection point.
    """
    __tablename__ = "brand_checklist_items"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # e.g., "maruti_swift_brake_pad"
    checklist_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("brand_checklists.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Category (links to repair option)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # "brakes", "ac", "engine"

    # Item details
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    name_hindi: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Expected values for validation display
    min_value: Mapped[str | None] = mapped_column(String(50), nullable=True)  # "3mm"
    max_value: Mapped[str | None] = mapped_column(String(50), nullable=True)  # "10mm"
    unit: Mapped[str | None] = mapped_column(String(20), nullable=True)  # "mm", "psi"

    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    checklist: Mapped["BrandChecklist"] = relationship(
        "BrandChecklist",
        back_populates="items",
    )

    def __repr__(self):
        return f"<BrandChecklistItem {self.id}: {self.name}>"


# =============================================================================
# Service Type Rules
# =============================================================================

class ServiceTypeRule(Base, TimestampMixin):
    """
    Rules for auto-suggesting service type based on vehicle history.

    Example rules:
    - 0 services → Free Service 1
    - 1 service → Free Service 2
    - 2 services → Free Service 3
    - 3+ services → Paid Service
    """
    __tablename__ = "service_type_rules"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=True,  # NULL = system default
        index=True,
    )

    # Conditions
    service_count_min: Mapped[int] = mapped_column(Integer, nullable=False)
    service_count_max: Mapped[int | None] = mapped_column(Integer, nullable=True)  # NULL = no upper limit
    mileage_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mileage_max: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Suggested service type
    suggested_service_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # Values: "free_service_1", "free_service_2", "free_service_3", "paid_service"

    priority: Mapped[int] = mapped_column(Integer, default=0)  # Higher = checked first
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    def __repr__(self):
        return f"<ServiceTypeRule services={self.service_count_min}-{self.service_count_max} → {self.suggested_service_type}>"
