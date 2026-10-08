import uuid
from sqlalchemy import String, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import Base, TimestampMixin


class Review(Base, TimestampMixin):
    """
    Human-in-the-loop review audit and decision.
    Every clinical action is verified and signed off by a human coordinator/clinician.
    """
    __tablename__ = "reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), index=True, nullable=False)
    task_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("tasks.id"), index=True, nullable=True)
    reviewer_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reviewer_role: Mapped[str] = mapped_column(String(32), default="clinician", nullable=False)
    
    # Decisions: pending, approved, rejected, modified
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    clinical_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    case = relationship("Case", back_populates="reviews")
    task = relationship("Task", back_populates="reviews")
