import uuid
from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import Base, TimestampMixin


class Case(Base, TimestampMixin):
    """
    Hospital discharge coordination case.
    Single source of truth in PostgreSQL.
    """
    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    synthetic_mrn: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True, nullable=False)
    patient_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hospital_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(String(200), default="Post-discharge follow-up plan", nullable=False)
    primary_diagnosis: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_coordinator_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    discharge_date: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # Relationships
    tasks = relationship("Task", back_populates="case", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="case", cascade="all, delete-orphan")
