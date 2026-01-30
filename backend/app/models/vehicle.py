from sqlalchemy import String, Integer, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, List
import uuid

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.job_card import JobCard


class Vehicle(Base, TimestampMixin):
    """Vehicle model with customer information."""

    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Vehicle Information
    registration_no: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    make: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    variant: Mapped[str | None] = mapped_column(String(100), nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    color: Mapped[str | None] = mapped_column(String(50), nullable=True)
    vin: Mapped[str | None] = mapped_column(String(50), nullable=True)
    engine_no: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Customer Information
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    customer_phone: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        index=True,
    )
    customer_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_address: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    tenant: Mapped["Tenant"] = relationship(
        "Tenant",
        back_populates="vehicles",
    )
    job_cards: Mapped[List["JobCard"]] = relationship(
        "JobCard",
        back_populates="vehicle",
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "registration_no",
            name="uq_tenant_registration",
        ),
    )

    def __repr__(self) -> str:
        return f"<Vehicle {self.registration_no} - {self.make} {self.model}>"
