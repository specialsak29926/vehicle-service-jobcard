"""AI diagnosis logging model for audit trail."""

from sqlalchemy import String, Integer, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING
import uuid

from app.core.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.job_card import JobCard


class AIDiagnosisLog(Base, TimestampMixin):
    """Audit log for AI diagnosis calls."""

    __tablename__ = "ai_diagnosis_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    job_card_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("job_cards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    prompt_template: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    response_text: Mapped[str] = mapped_column(Text, nullable=False)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    job_card: Mapped["JobCard"] = relationship("JobCard")

    def __repr__(self) -> str:
        return f"<AIDiagnosisLog {self.id} - {self.prompt_template}>"
