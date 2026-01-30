"""Parts catalog and estimates models."""

from sqlalchemy import String, Integer, Boolean, ForeignKey, Text, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, List, Optional
from decimal import Decimal
import uuid

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.category import IssueCategory
    from app.models.job_card import JobCardIssue


class PartsCatalog(Base, TimestampMixin):
    """Master parts catalog."""

    __tablename__ = "parts_catalog"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    part_number: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    oem_compatible: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    estimates: Mapped[List["IssuePartsEstimate"]] = relationship(
        "IssuePartsEstimate",
        back_populates="part_catalog",
    )

    def __repr__(self) -> str:
        return f"<PartsCatalog {self.part_number}: {self.name}>"


class IssuePartsEstimate(Base, TimestampMixin):
    """Parts estimate for a job card issue."""

    __tablename__ = "issue_parts_estimates"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    job_card_issue_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("job_card_issues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    part_catalog_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("parts_catalog.id"),
        nullable=True,
    )
    part_name: Mapped[str] = mapped_column(String(255), nullable=False)
    part_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_ai_suggested: Mapped[bool] = mapped_column(Boolean, default=True)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    job_card_issue: Mapped["JobCardIssue"] = relationship(
        "JobCardIssue",
        back_populates="parts_estimates",
    )
    part_catalog: Mapped[Optional["PartsCatalog"]] = relationship(
        "PartsCatalog",
        back_populates="estimates",
    )

    def __repr__(self) -> str:
        return f"<IssuePartsEstimate {self.part_name} x{self.quantity}>"


class LaborRate(Base, TimestampMixin):
    """Labor rates per tenant and category."""

    __tablename__ = "labor_rates"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("issue_categories.id"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    hourly_rate: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    skill_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    category: Mapped[Optional["IssueCategory"]] = relationship(
        "IssueCategory",
    )

    def __repr__(self) -> str:
        return f"<LaborRate {self.name}: {self.hourly_rate}/hr>"
