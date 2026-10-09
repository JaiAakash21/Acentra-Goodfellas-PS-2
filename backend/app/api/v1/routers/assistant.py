"""CarePlan Assistant endpoints. Patient-scoped, grounded, non-clinical."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import CurrentUser, require_patient, resolve_self_patient
from app.db.session import get_db
from app.security.rate_limit import limiter
from app.services import assistant_service

router = APIRouter(prefix="/chat", tags=["assistant"])

ASSISTANT_SCOPE_NOTE = (
    "This assistant only reads your approved discharge follow-up plan. It does "
    "not give medical advice and cannot change any instruction."
)


class SessionCreateRequest(BaseModel):
    language: str | None = Field(default=None, max_length=8)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role: str
    content: str
    language: str | None = None
    response_category: str | None = None
    cited_record_ids: list[dict[str, Any]] | None = None
    escalation_review_id: int | None = None
    created_at: datetime


class SessionResponse(BaseModel):
    session_uid: str
    language: str
    case_id: int | None = None
    messages: list[MessageResponse]
    scope_note: str = ASSISTANT_SCOPE_NOTE


class AskRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    language: str | None = Field(default=None, max_length=8)


class AskResponse(BaseModel):
    reply: MessageResponse
    category: str
    citations: list[dict[str, Any]]
    escalation_review_id: int | None = None
    scope_note: str = ASSISTANT_SCOPE_NOTE


@router.post(
    "/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start an assistant session",
)
def create_session(
    payload: SessionCreateRequest | None = None,
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> SessionResponse:
    patient = resolve_self_patient(current, db)
    session = assistant_service.create_session(
        db,
        patient=patient,
        user_id=current.id,
        language=(payload.language if payload else None),
    )
    return SessionResponse(
        session_uid=session.session_uid,
        language=session.language,
        case_id=session.case_id,
        messages=[MessageResponse.model_validate(m) for m in session.messages],
    )


@router.get(
    "/sessions/{session_uid}", response_model=SessionResponse, summary="Get a session"
)
def get_session(
    session_uid: str,
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> SessionResponse:
    patient = resolve_self_patient(current, db)
    session = assistant_service.get_session(
        db, session_uid=session_uid, patient_id=patient.id
    )
    return SessionResponse(
        session_uid=session.session_uid,
        language=session.language,
        case_id=session.case_id,
        messages=[MessageResponse.model_validate(m) for m in session.messages],
    )


@router.post(
    "/sessions/{session_uid}/messages",
    response_model=AskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ask the assistant a question about your plan",
)
def ask(
    session_uid: str,
    payload: AskRequest,
    current: CurrentUser = Depends(require_patient),
    db: Session = Depends(get_db),
) -> AskResponse:
    limiter.check(f"chat:{current.id}", get_settings().rate_limit_sensitive_per_minute)
    patient = resolve_self_patient(current, db)
    session = assistant_service.get_session(
        db, session_uid=session_uid, patient_id=patient.id
    )
    answer, message = assistant_service.ask(
        db,
        session=session,
        patient=patient,
        user_id=current.id,
        question=payload.message,
        language_override=payload.language,
    )
    return AskResponse(
        reply=MessageResponse.model_validate(message),
        category=answer.category.value,
        citations=answer.citations,
        escalation_review_id=answer.escalation_review_id,
    )
