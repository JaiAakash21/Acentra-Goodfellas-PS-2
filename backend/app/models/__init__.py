"""Model registry. Importing this module registers every table on Base."""

from app.db.base import Base
from app.models.clinical import (
    AgentRun,
    Appointment,
    DischargeCase,
    DischargeDocument,
    EvidenceCitation,
    ExtractedInstruction,
    LabTest,
    Medication,
    WarningSign,
)
from app.models.directory import Facility, Provider, ProviderLanguage, ProviderService
from app.models.identity import (
    Hospital,
    Patient,
    RefreshToken,
    User,
    UserHospitalMembership,
)
from app.models.ops import (
    AuditLog,
    ChatbotMessage,
    ChatbotSession,
    IdempotencyKey,
    Notification,
    Review,
)
from app.models.tasks import CareTask, TaskCompletion

__all__ = [
    "Base",
    "AgentRun",
    "Appointment",
    "AuditLog",
    "CareTask",
    "ChatbotMessage",
    "ChatbotSession",
    "DischargeCase",
    "DischargeDocument",
    "EvidenceCitation",
    "ExtractedInstruction",
    "Facility",
    "Hospital",
    "IdempotencyKey",
    "LabTest",
    "Medication",
    "Notification",
    "Patient",
    "Provider",
    "ProviderLanguage",
    "ProviderService",
    "RefreshToken",
    "Review",
    "TaskCompletion",
    "User",
    "UserHospitalMembership",
    "WarningSign",
]
