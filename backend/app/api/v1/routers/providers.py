"""Provider directory and informational matching. Results come from MySQL only."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agents.provider_match import MATCH_DISCLAIMER, match_providers
from app.core.deps import CurrentUser, get_current_user
from app.db.session import get_db
from app.models.directory import Provider

router = APIRouter(prefix="/providers", tags=["providers"])


class ProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    display_name: str
    code: str
    provider_type: str
    specialty: str | None = None
    qualification_text: str | None = None
    phone: str | None = None
    is_synthetic: bool
    is_active: bool
    facility_name: str | None = None
    facility_city: str | None = None
    services: list[str] = []
    languages: list[str] = []


class MatchCandidateResponse(BaseModel):
    provider_id: int
    provider_name: str
    provider_type: str
    specialty: str | None = None
    facility_name: str | None = None
    facility_city: str | None = None
    facility_address: str | None = None
    phone: str | None = None
    languages: list[str]
    matched_service_code: str | None = None
    matched_service_name: str | None = None
    score: int
    match_reasons: list[str]
    is_synthetic: bool


class MatchResponse(BaseModel):
    query_terms: list[str]
    service_codes: list[str]
    candidates: list[MatchCandidateResponse]
    disclaimer: str
    note: str | None = None


def _to_provider(provider: Provider) -> ProviderResponse:
    payload = ProviderResponse.model_validate(provider)
    payload.facility_name = provider.facility.name if provider.facility else None
    payload.facility_city = provider.facility.city if provider.facility else None
    payload.services = [s.service_name for s in provider.services if s.is_active]
    payload.languages = sorted({l.language.value for l in provider.languages})
    return payload


@router.get("", response_model=list[ProviderResponse], summary="Browse the directory")
def list_providers(
    specialty: str | None = Query(default=None, max_length=120),
    city: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    _current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProviderResponse]:
    stmt = (
        select(Provider)
        .options(
            selectinload(Provider.services),
            selectinload(Provider.languages),
            selectinload(Provider.facility),
        )
        .where(Provider.is_active.is_(True))
    )
    if specialty:
        stmt = stmt.where(Provider.specialty.ilike(f"%{specialty.strip()}%"))

    rows = list(db.execute(stmt.order_by(Provider.display_name).limit(limit)).scalars().all())
    if city:
        needle = city.strip().lower()
        rows = [
            p
            for p in rows
            if p.facility is not None and needle in (p.facility.city or "").lower()
        ]
    return [_to_provider(p) for p in rows]


@router.get("/match", response_model=MatchResponse, summary="Informational provider match")
def match(
    service_text: str | None = Query(default=None, max_length=240),
    service_code: str | None = Query(default=None, max_length=60),
    specialty: str | None = Query(default=None, max_length=120),
    city: str | None = Query(default=None, max_length=120),
    language: str | None = Query(default=None, max_length=8),
    limit: int = Query(default=5, ge=1, le=25),
    _current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MatchResponse:
    result = match_providers(
        db,
        service_text=service_text,
        service_code=service_code,
        specialty=specialty,
        city=city,
        language=language,
        limit=limit,
    )
    return MatchResponse(
        query_terms=result.query_terms,
        service_codes=result.service_codes,
        candidates=[
            MatchCandidateResponse(**vars(c)) for c in result.candidates
        ],
        disclaimer=MATCH_DISCLAIMER,
        note=result.note,
    )
