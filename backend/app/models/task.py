import uuid
from sqlalchemy import String, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import Base, TimestampMixin


class Task(Base, TimestampMixin):
    """
    Care coordination task (e.g., follow-up appointment, medication reconciliation).
    Every clinical task requires human review by default.
    """
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(64), default="general", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending_review", index=True, nullable=False)
    
    # Human-in-the-loop requirement: clinical decisions must be human-reviewable
    requires_human_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_clinical: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    assigned_role: Mapped[str | None] = mapped_column(String(32), default="coordinator", nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    # Relationships
    case = relationship("Case", back_populates="tasks")
    reviews = relationship("Review", back_populates="task", cascade="all, delete-orphan")
