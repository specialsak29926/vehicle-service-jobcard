from sqlalchemy import String, Integer, Boolean, ForeignKey, Text, Float, Enum, DateTime, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, List, Optional
from datetime import datetime
from decimal import Decimal
import uuid
import enum

from app.core.database import Base, TimestampMixin
from app.models.dealership_template import ServiceType, FreeServiceEligibility

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.user import User
    from app.models.vehicle import Vehicle
    from app.models.category import StandardIssue
    from app.models.parts import IssuePartsEstimate
    from app.models.dealership_template import (
        ServiceSubcategory,
        SubcategoryChecklistItem,
    )
    from app.models.conversation_session import ConversationSession


class JobCardLevel(str, enum.Enum):
    """Job card progression level in 3-tier system."""

    CUSTOMER = "customer"      # Level 1: Raw customer input
    DEALER = "dealer"          # Level 2: AI-processed structured selections
    TECHNICIAN = "technician"  # Level 3: Physical inspection + quote


class JobCardStatus(str, enum.Enum):
    """Job card status enumeration."""

    # Legacy statuses (for backward compatibility)
    UPLOADING = "uploading"      # Audio being uploaded
    PROCESSING = "processing"    # AI pipeline running
    REVIEW = "review"            # Awaiting human review
    APPROVED = "approved"        # Finalized
    REOPENED = "reopened"        # Reopened for editing
    REJECTED = "rejected"        # Rejected/cancelled

    # New 3-tier workflow statuses
    CUSTOMER_SUBMITTED = "customer_submitted"      # Customer level - raw input captured
    READY_FOR_AI = "ready_for_ai"                  # Ready for AI processing to dealer level
    AI_PROCESSING = "ai_processing"                # AI analyzing customer complaint
    DEALER_REVIEW = "dealer_review"                # Dealer level - awaiting dealer confirmation
    READY_FOR_INSPECTION = "ready_for_inspection"  # Dealer confirmed, needs technician
    INSPECTION_IN_PROGRESS = "inspection_in_progress"  # Technician inspecting
    QUOTE_READY = "quote_ready"                    # Technician level - quote generated
    AWAITING_APPROVAL = "awaiting_approval"        # Quote sent to customer
    PARTIALLY_APPROVED = "partially_approved"      # Customer approved some items
    WORK_IN_PROGRESS = "work_in_progress"          # Approved work being done
    WORK_COMPLETED = "work_completed"              # Technician finished work, pending QC/delivery
    READY_FOR_DELIVERY = "ready_for_delivery"      # QC/test drive done, ready for customer pickup
    DELIVERED = "delivered"                         # Vehicle handed over to customer
    COMPLETED = "completed"                        # Service complete (legacy alias)
    CANCELLED = "cancelled"                        # Cancelled by any party


class InputType(str, enum.Enum):
    """Input type for job card creation."""

    AUDIO = "audio"
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    MULTIMODAL = "multimodal"  # Audio/text + images/video combined


class CreatedByType(str, enum.Enum):
    """Who created the job card."""

    ADVISOR = "advisor"
    CUSTOMER = "customer"


class PriorityLevel(str, enum.Enum):
    """Priority level for job card."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SeverityLevel(str, enum.Enum):
    """Severity level for issues."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FuelLevel(str, enum.Enum):
    """Fuel level at vehicle check-in."""

    EMPTY = "empty"
    QUARTER = "quarter"          # 1/4 tank
    HALF = "half"                # 1/2 tank
    THREE_QUARTER = "three_quarter"  # 3/4 tank
    FULL = "full"


class WarrantyType(str, enum.Enum):
    """Warranty classification for the job card."""

    WARRANTY = "warranty"                    # Under manufacturer warranty
    NON_WARRANTY = "non_warranty"            # Out of warranty / paid service
    EXTENDED_WARRANTY = "extended_warranty"  # Extended warranty plan
    GOODWILL = "goodwill"                    # Goodwill repair by dealer/OEM


class JobCard(Base, TimestampMixin):
    """Job card model."""

    __tablename__ = "job_cards"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Customer who submitted the job card (set during conversation)
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    # Vehicle (nullable for customer-level job cards, set during dealer processing)
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("vehicles.id"),
        nullable=True,
        index=True,
    )

    # Service advisor (nullable for customer-created job cards)
    advisor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    # Input Type
    input_type: Mapped[InputType] = mapped_column(
        Enum(InputType),
        default=InputType.AUDIO,
        nullable=False,
    )
    text_input: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_type: Mapped[CreatedByType] = mapped_column(
        Enum(CreatedByType),
        default=CreatedByType.ADVISOR,
        nullable=False,
    )

    # Audio & Transcript
    audio_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    processed_audio_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    audio_duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    preprocessing_metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Media Files (Images/Videos) - Optional attachments
    # Structure: [{"path": "tenant/media/uuid.jpg", "type": "image", "order": 1, "original_filename": "photo.jpg"}, ...]
    media_file_paths: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # VLM Analysis Results
    # Structure: {"damage_descriptions": [...], "visible_parts": [...], "severity_indicators": [...], "confidence": 0.85}
    visual_analysis: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # AI Diagnosis
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority_level: Mapped[PriorityLevel | None] = mapped_column(
        Enum(PriorityLevel),
        nullable=True,
    )
    total_estimated_cost: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    total_estimated_labor_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )

    # Status
    status: Mapped[JobCardStatus] = mapped_column(
        Enum(JobCardStatus),
        default=JobCardStatus.UPLOADING,
        nullable=False,
        index=True,
    )

    # Reopen Workflow
    version: Mapped[int] = mapped_column(Integer, default=1)
    reopen_count: Mapped[int] = mapped_column(Integer, default=0)
    reopen_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reopened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    reopened_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    # Approval
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )

    # Processing
    processing_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    processing_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    manual_entry_required: Mapped[bool] = mapped_column(Boolean, default=False)

    # Dealership Template Fields (Legacy)
    overall_service_type: Mapped[ServiceType | None] = mapped_column(
        Enum(ServiceType, name="service_type", create_type=False),
        nullable=True,
    )
    is_free_service: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    free_service_reason: Mapped[FreeServiceEligibility | None] = mapped_column(
        Enum(FreeServiceEligibility, name="free_service_eligibility", create_type=False),
        nullable=True,
    )
    service_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checklist_completed: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    checklist_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==========================================================================
    # 3-TIER STRUCTURED JOB CARD FIELDS
    # ==========================================================================

    # Job Card Level (CUSTOMER → DEALER → TECHNICIAN)
    level: Mapped[JobCardLevel | None] = mapped_column(
        Enum(JobCardLevel, name="job_card_level"),
        nullable=True,
        default=None,  # NULL for legacy job cards
    )

    # ─────────────────────────────────────────────────────────────────────────
    # CUSTOMER LEVEL DATA (raw, unprocessed from voice conversation)
    # ─────────────────────────────────────────────────────────────────────────
    conversation_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conversation_sessions.id"),
        nullable=True,
        index=True,
    )

    # Customer Details (collected from voice conversation)
    customer_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )  # Customer name from voice
    customer_phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )  # Phone number for identification
    customer_type_collected: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )  # "new" or "returning" - from conversation

    # Vehicle Details (collected from voice - especially for new customers)
    vehicle_registration_collected: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )  # Registration number from voice
    vehicle_make_collected: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )  # Make from voice (for new vehicles)
    vehicle_model_collected: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )  # Model from voice (for new vehicles)
    vehicle_year_collected: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )  # Year from voice (for new vehicles)
    vehicle_mileage_collected: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )  # Current mileage reading

    # Service History Context (for returning customers)
    # Structure: {"total_visits": 5, "last_visit": "2024-01-15", "last_service": "Paid Service", "previous_issues": [...]}
    service_history_context: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Problem Description
    raw_customer_complaint: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Exact voice transcription - unprocessed
    customer_feedback: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Optional feedback on last service

    # Timestamps for customer journey
    customer_arrived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )  # When customer arrived at service center
    conversation_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )  # When voice conversation finished

    # ─────────────────────────────────────────────────────────────────────────
    # DEALER LEVEL DATA (structured selections - AI suggested, dealer confirmed)
    # ─────────────────────────────────────────────────────────────────────────
    # Structured Service Type (radio button selection)
    structured_service_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )  # "free_service_1", "free_service_2", "free_service_3", "paid_service", "other_repairs"
    service_type_ai_suggested: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )  # Was this auto-suggested by AI?
    service_type_ai_confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )  # AI confidence score

    # Maintenance Checkboxes (JSONB array of selected option IDs)
    # ["tune_up", "wheel_alignment", "tyre_balancing", "other_maintenance"]
    maintenance_selections: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    other_maintenance_specify: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )  # Text when "other_maintenance" is selected

    # Repair Checkboxes (JSONB array of selected option IDs)
    # ["brakes", "ac_cooling", "suspension", "engine_repair", ...]
    repair_selections: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    other_repair_specify: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )  # Text when "other_repair" is selected

    # AI Selection metadata
    ai_selections_metadata: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )  # {"matched_keywords": [...], "confidence_scores": {...}, "processing_time_ms": 123}

    # Brand-Specific Checklist
    brand_checklist_id: Mapped[str | None] = mapped_column(
        String(50),
        ForeignKey("brand_checklists.id"),
        nullable=True,
    )  # "maruti_swift", "maruti_generic", "default_generic"

    # Checklist Selections (JSONB array of checked item IDs from brand checklist)
    checklist_selections: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )  # ["maruti_swift_brakes_1", "maruti_swift_ac_1", ...]

    # Dealer confirmation
    dealer_confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    dealer_confirmed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )
    dealer_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Dealer's assessment/notes for the technician

    # ─────────────────────────────────────────────────────────────────────────
    # TECHNICIAN LEVEL DATA (inspection results from physical check)
    # ─────────────────────────────────────────────────────────────────────────
    assigned_technician_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )
    inspection_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    inspection_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Inspection Findings per Checklist Item (JSONB array)
    # [
    #   {
    #     "checklist_item_id": "maruti_swift_brakes_1",
    #     "status": "needs_replacement",  # ok, needs_attention, needs_replacement, not_applicable
    #     "reading": "2mm",
    #     "notes": "Pads worn below minimum",
    #     "parts": [{"part_id": "BP-1234", "name": "Front Brake Pads", "price": 2500, "qty": 1}],
    #     "labor_hours": 1.0,
    #     "severity": "critical",  # critical, recommended, minor
    #     "photos": ["path/to/photo1.jpg"]
    #   }
    # ]
    inspection_findings: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Additional Issues Found (not in original complaint)
    # [
    #   {
    #     "id": "uuid",
    #     "category": "wipers",
    #     "description": "Wiper blades cracked",
    #     "parts": [...],
    #     "labor_hours": 0.25,
    #     "severity": "minor",
    #     "photos": []
    #   }
    # ]
    additional_findings: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Quote Summary
    parts_total: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    labor_total: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    tax_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    quote_grand_total: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    quote_generated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    quote_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Technician Work Order (LLM-generated comprehensive work instructions)
    technician_work_order: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="LLM-generated work order with problem summary, root cause, actions, instructions",
    )

    # Guided Repair Steps (expanded from work order, with AI-generated image URLs)
    guided_repair_steps: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Cached guided repair steps with image URLs for technician walkthrough",
    )

    # Cost Estimation (AI-generated, progressively detailed across levels)
    # Structure: {"min_inr": 3000, "max_inr": 5000}
    estimated_cost_range: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="AI-estimated cost range from dealer processing, shown at customer level",
    )

    # ─────────────────────────────────────────────────────────────────────────
    # CUSTOMER APPROVAL DATA
    # ─────────────────────────────────────────────────────────────────────────
    # Array of finding IDs that customer approved
    approved_findings: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    # Array of finding IDs that customer declined
    declined_findings: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )
    # Total for approved items only
    approved_total: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )
    customer_approval_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    customer_signature: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Base64 encoded signature image for quote approval

    # ─────────────────────────────────────────────────────────────────────────
    # VEHICLE CHECK-IN & INTAKE
    # ─────────────────────────────────────────────────────────────────────────
    fuel_level_at_arrival: Mapped[FuelLevel | None] = mapped_column(
        Enum(FuelLevel, name="fuel_level"),
        nullable=True,
    )  # Fuel gauge reading at check-in
    pre_service_condition: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Pre-service vehicle condition: body marks, exterior/interior notes, photos",
    )  # {"exterior_notes": "", "interior_notes": "", "body_marks": [{"location": "...", "type": "...", "notes": "..."}], "photos": ["path/..."], "comments": ""}
    expected_delivery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )  # Promised delivery date/time

    # ─────────────────────────────────────────────────────────────────────────
    # TECHNICIAN VEHICLE HANDOVER ACKNOWLEDGEMENT
    # ─────────────────────────────────────────────────────────────────────────
    technician_acknowledgement_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )  # When technician acknowledged receiving the vehicle
    technician_acknowledgement_signature: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Base64 encoded technician signature at handover

    # ─────────────────────────────────────────────────────────────────────────
    # SERVICE CLOSURE DATA
    # ─────────────────────────────────────────────────────────────────────────
    completed_work: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Actual work completed by technician",
    )  # [{"finding_id": "...", "action_done": "Replaced brake pads", "notes": "OEM parts used", "completed_at": "..."}]
    parts_actually_used: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Actual parts used (vs estimated)",
    )  # [{"part_name": "...", "part_number": "...", "quantity": 1, "unit_price": 2500, "warranty_covered": false}]
    old_parts_return_status: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Old/replaced parts return tracking",
    )  # [{"part_name": "Brake Pad", "returned_to_customer": true, "notes": ""}]
    test_drive_completed: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )  # Was a test drive done after service?
    test_drive_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Test drive observations
    test_drive_completed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )  # Who performed the test drive

    # ─────────────────────────────────────────────────────────────────────────
    # WARRANTY CLASSIFICATION
    # ─────────────────────────────────────────────────────────────────────────
    warranty_type: Mapped[WarrantyType | None] = mapped_column(
        Enum(WarrantyType, name="warranty_type"),
        nullable=True,
    )  # Overall warranty classification for this job card

    # ─────────────────────────────────────────────────────────────────────────
    # DELIVERY / CUSTOMER HANDOVER
    # ─────────────────────────────────────────────────────────────────────────
    actual_delivery_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )  # When vehicle was actually delivered to customer
    delivery_customer_signature: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )  # Base64 encoded customer signature at vehicle pickup (separate from quote approval)
    delivery_acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )  # When customer acknowledged receiving the vehicle

    # Relationships
    tenant: Mapped["Tenant"] = relationship(
        "Tenant",
        back_populates="job_cards",
    )
    customer: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[customer_id],
    )
    vehicle: Mapped[Optional["Vehicle"]] = relationship(
        "Vehicle",
        back_populates="job_cards",
    )
    advisor: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="job_cards",
        foreign_keys=[advisor_id],
    )
    issues: Mapped[List["JobCardIssue"]] = relationship(
        "JobCardIssue",
        back_populates="job_card",
        cascade="all, delete-orphan",
    )
    history: Mapped[List["JobCardHistory"]] = relationship(
        "JobCardHistory",
        back_populates="job_card",
        cascade="all, delete-orphan",
    )

    # 3-Tier System Relationships
    conversation_session: Mapped[Optional["ConversationSession"]] = relationship(
        "ConversationSession",
        foreign_keys=[conversation_session_id],
    )
    assigned_technician: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[assigned_technician_id],
    )
    dealer_confirmed_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[dealer_confirmed_by_id],
    )
    test_drive_completed_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[test_drive_completed_by_id],
    )

    def __repr__(self) -> str:
        return f"<JobCard {self.id} - {self.status}>"

    @property
    def is_structured(self) -> bool:
        """Check if this is a structured 3-tier job card."""
        return self.level is not None


class JobCardIssue(Base, TimestampMixin):
    """Extracted issue from job card."""

    __tablename__ = "job_card_issues"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    job_card_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("job_cards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Extracted Data
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Audio Timestamps
    start_time_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    end_time_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Category Mapping (Legacy)
    standard_issue_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("standard_issues.id"),
        nullable=True,
    )
    category_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_other: Mapped[bool] = mapped_column(Boolean, default=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=False)

    # Dealership Template Mapping
    subcategory_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("service_subcategories.id"),
        nullable=True,
    )
    checklist_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("subcategory_checklist_items.id"),
        nullable=True,
    )
    determined_service_type: Mapped[ServiceType | None] = mapped_column(
        Enum(ServiceType, name="service_type", create_type=False),
        nullable=True,
    )
    free_service_eligible: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    free_service_reason: Mapped[FreeServiceEligibility | None] = mapped_column(
        Enum(FreeServiceEligibility, name="free_service_eligibility", create_type=False),
        nullable=True,
    )
    regex_match_pattern: Mapped[str | None] = mapped_column(String(255), nullable=True)
    match_method: Mapped[str | None] = mapped_column(String(20), nullable=True)  # 'regex', 'llm', 'keyword', 'fallback'

    # AI Diagnosis
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_solution: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[SeverityLevel | None] = mapped_column(
        Enum(SeverityLevel),
        nullable=True,
    )
    estimated_labor_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True,
    )
    diagnosis_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Human Edits
    manually_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    edited_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    edited_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )
    edited_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    job_card: Mapped["JobCard"] = relationship(
        "JobCard",
        back_populates="issues",
    )
    standard_issue: Mapped[Optional["StandardIssue"]] = relationship(
        "StandardIssue",
        back_populates="job_card_issues",
    )
    parts_estimates: Mapped[List["IssuePartsEstimate"]] = relationship(
        "IssuePartsEstimate",
        back_populates="job_card_issue",
        cascade="all, delete-orphan",
    )
    subcategory: Mapped[Optional["ServiceSubcategory"]] = relationship(
        "ServiceSubcategory",
        foreign_keys=[subcategory_id],
    )
    checklist_item: Mapped[Optional["SubcategoryChecklistItem"]] = relationship(
        "SubcategoryChecklistItem",
        foreign_keys=[checklist_item_id],
    )

    def __repr__(self) -> str:
        return f"<JobCardIssue {self.id}: {self.raw_text[:50]}...>"


class JobCardHistory(Base, TimestampMixin):
    """Audit trail for job card changes."""

    __tablename__ = "job_card_history"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    job_card_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("job_cards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    # Snapshot
    issues_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    transcript_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Action
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    action_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )
    action_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    job_card: Mapped["JobCard"] = relationship(
        "JobCard",
        back_populates="history",
    )

    def __repr__(self) -> str:
        return f"<JobCardHistory {self.job_card_id} v{self.version}>"
