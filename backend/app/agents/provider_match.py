"""Informational provider matching.

Every candidate comes from a MySQL row. There is no generated provider, no
generated address, no availability and no booking. Each result carries the
fields it matched on so a user can see why it appeared, and the disclaimer
below travels with the payload so no UI can drop it by accident.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.directory import Facility, Provider, ProviderService

MATCH_DISCLAIMER = (
    "Informational provider match only — not an appointment booking or medical "
    "recommendation. All provider records in this system are synthetic."
)

# Maps the words a discharge summary uses to the service codes we store.
SERVICE_SYNONYMS: dict[str, list[str]] = {
    "CBC": ["cbc", "complete blood count", "haemogram", "hemogram", "blood count"],
    "LIPID": ["lipid profile", "lipid", "cholesterol"],
    "FBS": ["fasting blood glucose", "fasting blood sugar", "fbs", "fasting glucose"],
    "HBA1C": ["hba1c", "glycated haemoglobin", "glycosylated"],
    "ECG": ["ecg", "ekg", "electrocardiogram"],
    "ECHO": ["echo", "echocardiogram", "echocardiography"],
    "XRAY": ["x-ray", "xray", "x ray", "radiograph"],
    "RFT": ["rft", "renal function", "kidney function", "creatinine", "urea"],
    "LFT": ["lft", "liver function"],
    "INR": ["inr", "pt/inr", "prothrombin"],
    "URINE": ["urine routine", "urine analysis", "urinalysis"],
    "CARDIOLOGY": ["cardiology", "cardiac", "heart", "cardiologist"],
    "ORTHOPAEDICS": ["orthopaedic", "orthopedic", "orthopaedics", "orthopedics", "bone", "fracture"],
    "PHYSIOTHERAPY": ["physiotherapy", "physio", "rehabilitation", "rehab"],
    "GENERAL_MEDICINE": ["general medicine", "physician", "internal medicine"],
    "NEPHROLOGY": ["nephrology", "kidney", "renal", "nephrologist"],
    "DERMATOLOGY": ["dermatology", "skin", "dermatologist"],
    "WOUND_CARE": ["wound care", "dressing", "suture removal"],
}

_SYNONYM_LOOKUP: list[tuple[str, str]] = [
    (phrase, code) for code, phrases in SERVICE_SYNONYMS.items() for phrase in phrases
]
# Longest phrases first so "fasting blood sugar" wins over "blood".
_SYNONYM_LOOKUP.sort(key=lambda pair: len(pair[0]), reverse=True)


@dataclass
class MatchCandidate:
    provider_id: int
    provider_name: str
    provider_type: str
    specialty: str | None
    facility_name: str | None
    facility_city: str | None
    facility_address: str | None
    phone: str | None
    languages: list[str]
    matched_service_code: str | None
    matched_service_name: str | None
    score: int
    match_reasons: list[str] = field(default_factory=list)
    is_synthetic: bool = True


@dataclass
class MatchResult:
    query_terms: list[str]
    service_codes: list[str]
    candidates: list[MatchCandidate]
    disclaimer: str = MATCH_DISCLAIMER
    note: str | None = None

    @property
    def is_empty(self) -> bool:
        return not self.candidates


def resolve_service_codes(text: str | None) -> list[str]:
    """Map free text to known service codes. Unknown text yields nothing."""
    if not text:
        return []
    haystack = re.sub(r"\s+", " ", text.lower())
    found: list[str] = []
    for phrase, code in _SYNONYM_LOOKUP:
        if phrase in haystack and code not in found:
            found.append(code)
    return found


def match_providers(
    db: Session,
    *,
    service_text: str | None = None,
    service_code: str | None = None,
    specialty: str | None = None,
    city: str | None = None,
    language: str | None = None,
    limit: int = 5,
) -> MatchResult:
    """Find active synthetic providers that genuinely offer what was asked for."""
    codes: list[str] = []
    if service_code:
        codes.append(service_code.upper())
    codes.extend(c for c in resolve_service_codes(service_text) if c not in codes)
    codes.extend(c for c in resolve_service_codes(specialty) if c not in codes)

    if not codes:
        return MatchResult(
            query_terms=[t for t in (service_text, specialty) if t],
            service_codes=[],
            candidates=[],
            note=(
                "The follow-up need could not be mapped to a known service, so no "
                "provider was suggested. Nothing was guessed."
            ),
        )

    stmt = (
        select(Provider)
        .options(
            selectinload(Provider.services),
            selectinload(Provider.languages),
            selectinload(Provider.facility),
        )
        .join(ProviderService, ProviderService.provider_id == Provider.id)
        .where(
            Provider.is_active.is_(True),
            ProviderService.is_active.is_(True),
            ProviderService.service_code.in_(codes),
        )
        .distinct()
    )
    if city:
        stmt = stmt.outerjoin(Facility, Facility.id == Provider.facility_id).where(
            Facility.city.ilike(f"%{city.strip()}%")
        )

    providers = list(db.execute(stmt).scalars().all())

    candidates: list[MatchCandidate] = []
    for provider in providers:
        offered = [
            s for s in provider.services if s.is_active and s.service_code in codes
        ]
        if not offered:
            continue
        best = offered[0]
        langs = sorted({l.language.value for l in provider.languages})

        score = 0
        reasons: list[str] = []

        # Matching the first resolved code is the strongest signal.
        if best.service_code == codes[0]:
            score += 50
            reasons.append(f"Offers the requested service ({best.service_name}).")
        else:
            score += 30
            reasons.append(f"Offers a related service ({best.service_name}).")

        if specialty and provider.specialty:
            if provider.specialty.lower() in specialty.lower() or (
                specialty.lower() in provider.specialty.lower()
            ):
                score += 25
                reasons.append(f"Specialty matches ({provider.specialty}).")

        if city and provider.facility and provider.facility.city:
            if city.strip().lower() in provider.facility.city.lower():
                score += 20
                reasons.append(f"Located in {provider.facility.city}.")

        if language:
            if language in langs:
                score += 15
                reasons.append(f"Speaks {language}.")
            else:
                # Not a disqualifier, but the UI should be able to say so.
                reasons.append(
                    f"No record of {language} being spoken at this provider."
                )

        candidates.append(
            MatchCandidate(
                provider_id=provider.id,
                provider_name=provider.display_name,
                provider_type=provider.provider_type,
                specialty=provider.specialty,
                facility_name=provider.facility.name if provider.facility else None,
                facility_city=provider.facility.city if provider.facility else None,
                facility_address=(
                    provider.facility.address_line if provider.facility else None
                ),
                phone=provider.phone or (provider.facility.phone if provider.facility else None),
                languages=langs,
                matched_service_code=best.service_code,
                matched_service_name=best.service_name,
                score=score,
                match_reasons=reasons,
                is_synthetic=provider.is_synthetic,
            )
        )

    candidates.sort(key=lambda c: (-c.score, c.provider_name))
    trimmed = candidates[: max(1, min(limit, 25))]

    note = None
    if not trimmed:
        note = (
            "No active provider in the directory offers this service"
            + (f" in {city}." if city else ".")
            + " Nothing was invented to fill the gap."
        )

    return MatchResult(
        query_terms=[t for t in (service_text, specialty, city) if t],
        service_codes=codes,
        candidates=trimmed,
        note=note,
    )
