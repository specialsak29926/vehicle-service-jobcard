from sqlalchemy import String, Boolean, ForeignKey, Enum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, List, Optional
from datetime import datetime
import uuid
import enum

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.job_card import JobCard
    from app.models.session import Session


class UserRole(str, enum.Enum):
    """User roles enumeration."""

    ADMIN = "admin"           # Full access, can manage users
    DEALER = "dealer"         # Dealer role - can manage job cards
    ADVISOR = "advisor"       # Can create/edit job cards
    TECHNICIAN = "technician" # Technician role - performs inspections
    CUSTOMER = "customer"     # Customer role - submits service requests
    VIEWER = "viewer"         # Read-only access


class User(Base, TimestampMixin):
    """Service advisor / user model."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Phone-based authentication (no password)
    phone: Mapped[str] = mapped_column(
        String(15),
        unique=True,
        nullable=False,
        index=True,
    )
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Role
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole),
        default=UserRole.ADVISOR,
        nullable=False,
    )

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Profile
    profile_photo_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship(
        "Tenant",
        back_populates="users",
    )
    job_cards: Mapped[List["JobCard"]] = relationship(
        "JobCard",
        back_populates="advisor",
        foreign_keys="JobCard.advisor_id",
    )
    sessions: Mapped[List["Session"]] = relationship(
        "Session",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User {self.phone} ({self.role})>"

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def can_write(self) -> bool:
        return self.role in (UserRole.ADMIN, UserRole.ADVISOR)
