"""Synthetic provider/facility directory used for informational matching only.

Nothing here implies a real clinician, a real address, or a bookable slot.
Every row carries `is_synthetic` and the UI labels matches accordingly.
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import Language


class Facility(Base, TimestampMixin):
    __tablename__ = "facilities"
    __table_args__ = (
        Index("ix_facility_city_active", "city", "is_active"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    facility_type: Mapped[str] = mapped_column(String(60), nullable=False)  # CLINIC/DIAGNOSTIC/...
    address_line: Mapped[str | None] = mapped_column(String(300), nullable=True)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str | None] = mapped_column(String(120), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    opening_hours_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    providers: Mapped[list["Provider"]] = relationship(back_populates="facility")


class Provider(Base, TimestampMixin):
    __tablename__ = "providers"
    __table_args__ = (
        Index("ix_provider_specialty_active", "specialty", "is_active"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    provider_type: Mapped[str] = mapped_column(String(60), nullable=False)  # CLINICIAN/LAB/THERAPY
    specialty: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    qualification_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    facility_id: Mapped[int | None] = mapped_column(
        ForeignKey("facilities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    facility: Mapped["Facility | None"] = relationship(back_populates="providers")
    services: Mapped[list["ProviderService"]] = relationship(
        back_populates="provider", cascade="all, delete-orphan"
    )
    languages: Mapped[list["ProviderLanguage"]] = relationship(
        back_populates="provider", cascade="all, delete-orphan"
    )


class ProviderService(Base, TimestampMixin):
    """A service/test a provider offers (CBC, ECG, physiotherapy, cardiology...)."""

    __tablename__ = "provider_services"
    __table_args__ = (
        UniqueConstraint("provider_id", "service_code", name="uq_provider_service"),
        Index("ix_service_code_active", "service_code", "is_active"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        ForeignKey("providers.id", ondelete="CASCADE"), nullable=False
    )
    service_code: Mapped[str] = mapped_column(String(60), nullable=False)
    service_name: Mapped[str] = mapped_column(String(160), nullable=False)
    service_category: Mapped[str] = mapped_column(String(60), nullable=False)  # LAB/CONSULT/THERAPY
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    provider: Mapped["Provider"] = relationship(back_populates="services")


class ProviderLanguage(Base, TimestampMixin):
    __tablename__ = "provider_languages"
    __table_args__ = (
        UniqueConstraint("provider_id", "language", name="uq_provider_language"),
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        ForeignKey("providers.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[Language] = mapped_column(
        Enum(Language, native_enum=False, length=8), nullable=False, index=True
    )

    provider: Mapped["Provider"] = relationship(back_populates="languages")
