"""
Conversation Session Model - Tracks AI intake conversations.

Stores the state machine state, collected data, and audio segments
for the voice-first AI intake flow.
"""

from sqlalchemy import String, ForeignKey, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.orm.attributes import flag_modified
from typing import TYPE_CHECKING, Optional
from datetime import datetime
import uuid
import enum

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.user import User
    from app.models.vehicle import Vehicle
    from app.models.job_card import JobCard


class ConversationState(str, enum.Enum):
    """Conversation flow states."""

    # Initial
    WELCOME = "welcome"
    ASK_PHONE = "ask_phone"
    LOOKUP_CUSTOMER = "lookup_customer"

    # New customer flow
    ASK_NAME = "ask_name"
    ASK_VEHICLE_REG = "ask_vehicle_reg"
    ASK_VEHICLE_MAKE = "ask_vehicle_make"
    ASK_VEHICLE_MODEL = "ask_vehicle_model"
    ASK_VEHICLE_YEAR = "ask_vehicle_year"
    ASK_VEHICLE_MILEAGE = "ask_vehicle_mileage"

    # Returning customer flow
    CONFIRM_RETURNING = "confirm_returning"
    ASK_WHICH_VEHICLE = "ask_which_vehicle"

    # Feedback (optional)
    ASK_FEEDBACK = "ask_feedback"

    # Problem collection
    ASK_PROBLEM = "ask_problem"
    ASK_FOLLOWUP = "ask_followup"

    # Vehicle photos (customer uploads car + fuel meter photos)
    ASK_PHOTOS = "ask_photos"

    # Confirmation
    CONFIRM_SUMMARY = "confirm_summary"
    ASK_CORRECTION = "ask_correction"

    # Terminal states
    COMPLETE = "complete"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    ERROR = "error"


class CustomerType(str, enum.Enum):
    """Customer type for the session."""
    NEW = "new"
    RETURNING = "returning"
    UNKNOWN = "unknown"


class ConversationSession(Base, TimestampMixin):
    """
    Tracks ongoing AI intake conversations.

    The conversation session stores:
    - Current state in the state machine
    - All data collected from the customer
    - Audio segments for each response
    - Links to customer/vehicle once identified
    """

    __tablename__ = "conversation_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Identified customer/vehicle (set once identified)
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("vehicles.id"),
        nullable=True,
        index=True,
    )

    # Conversation state (stored as string, validated by Python enum)
    _state: Mapped[str] = mapped_column(
        'state',
        String(50),
        default=ConversationState.WELCOME.value,
        nullable=False,
        index=True,
    )
    _customer_type: Mapped[str] = mapped_column(
        'customer_type',
        String(20),
        default=CustomerType.UNKNOWN.value,
        nullable=False,
    )

    @property
    def state(self) -> ConversationState:
        return ConversationState(self._state)

    @state.setter
    def state(self, value: ConversationState) -> None:
        self._state = value.value if isinstance(value, ConversationState) else value

    @property
    def customer_type(self) -> CustomerType:
        return CustomerType(self._customer_type)

    @customer_type.setter
    def customer_type(self, value: CustomerType) -> None:
        self._customer_type = value.value if isinstance(value, CustomerType) else value

    # Collected data (JSONB for flexibility)
    # Structure: {
    #   "phone": "9876543210",
    #   "name": "Raj Kumar",
    #   "registration": "MH12AB1234",
    #   "vehicle_make": "Maruti",
    #   "vehicle_model": "Swift",
    #   "vehicle_year": 2022,
    #   "mileage": 25000,
    #   "problem_description": "Brake noise...",
    #   "followup_details": "Also AC not cooling...",
    #   "feedback": "Good service last time...",
    # }
    collected_data: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    # Audio segments collected during conversation
    # Structure: [
    #   {"state": "ask_phone", "audio_path": "tenant/conv/uuid.wav", "transcript": "9876543210", "timestamp": "..."},
    #   ...
    # ]
    audio_segments: Mapped[list] = mapped_column(
        JSONB,
        default=list,
        nullable=False,
    )

    # TTS audio cache (prompt audio paths for replay)
    # Structure: {"welcome": "tenant/tts/welcome.wav", "ask_phone": "tenant/tts/ask_phone.wav", ...}
    prompt_audio_cache: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    # Service history context (loaded for returning customers)
    # Structure: {
    #   "total_visits": 5,
    #   "last_visit_date": "2024-01-15",
    #   "last_service_type": "Routine service",
    #   "previous_issues": ["AC repair", "Brake pad replacement"],
    # }
    service_history_context: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Timestamps
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Resulting job card (set on completion)
    resulting_job_card_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("job_cards.id"),
        nullable=True,
    )

    # Error tracking
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(default=0)

    # Device/channel info
    device_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # "phone", "tablet", "kiosk"
    channel: Mapped[str | None] = mapped_column(String(50), nullable=True)  # "customer_app", "dealer_tablet"

    # Relationships
    tenant: Mapped["Tenant"] = relationship(
        "Tenant",
        foreign_keys=[tenant_id],
    )
    customer: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[customer_id],
    )
    vehicle: Mapped[Optional["Vehicle"]] = relationship(
        "Vehicle",
        foreign_keys=[vehicle_id],
    )
    resulting_job_card: Mapped[Optional["JobCard"]] = relationship(
        "JobCard",
        foreign_keys=[resulting_job_card_id],
    )

    def __repr__(self) -> str:
        return f"<ConversationSession {self.id} - {self.state.value}>"

    @property
    def is_complete(self) -> bool:
        """Check if conversation is in a terminal state."""
        return self.state in [
            ConversationState.COMPLETE,
            ConversationState.CANCELLED,
            ConversationState.TIMED_OUT,
            ConversationState.ERROR,
        ]

    @property
    def is_active(self) -> bool:
        """Check if conversation is still active."""
        return not self.is_complete

    def get_collected_field(self, field: str) -> Optional[str]:
        """Get a specific field from collected data."""
        return self.collected_data.get(field)

    def set_collected_field(self, field: str, value) -> None:
        """Set a field in collected data."""
        if self.collected_data is None:
            self.collected_data = {}
        self.collected_data[field] = value
        # Flag modification so SQLAlchemy detects the JSONB change
        flag_modified(self, 'collected_data')

    def add_audio_segment(
        self,
        state: str,
        audio_path: str,
        transcript: str,
    ) -> None:
        """Add an audio segment to the session."""
        if self.audio_segments is None:
            self.audio_segments = []
        self.audio_segments.append({
            "state": state,
            "audio_path": audio_path,
            "transcript": transcript,
            "timestamp": datetime.utcnow().isoformat(),
        })
        # Flag modification so SQLAlchemy detects the JSONB change
        flag_modified(self, 'audio_segments')
