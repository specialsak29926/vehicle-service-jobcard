from sqlalchemy import String, Integer, Boolean, ForeignKey, Text, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING, List
import uuid

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.job_card import JobCardIssue


class IssueCategory(Base, TimestampMixin):
    """Pre-defined issue category model."""

    __tablename__ = "issue_categories"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    issues: Mapped[List["StandardIssue"]] = relationship(
        "StandardIssue",
        back_populates="category",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<IssueCategory {self.name}>"


class StandardIssue(Base, TimestampMixin):
    """Pre-defined standard issue model."""

    __tablename__ = "standard_issues"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("issue_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[List[str] | None] = mapped_column(
        ARRAY(String),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    category: Mapped["IssueCategory"] = relationship(
        "IssueCategory",
        back_populates="issues",
    )
    job_card_issues: Mapped[List["JobCardIssue"]] = relationship(
        "JobCardIssue",
        back_populates="standard_issue",
    )

    def __repr__(self) -> str:
        return f"<StandardIssue {self.code}: {self.name}>"
