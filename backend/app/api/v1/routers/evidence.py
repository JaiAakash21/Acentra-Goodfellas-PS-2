"""Evidence inspector.

Returns the citation, its validation result, and the surrounding source text so
a reviewer or patient can see the quote in context. Access is scoped: a patient
may inspect evidence behind their own approved items only.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import (
    CurrentUser,
    assert_hospital_scope,
    get_current_user,
)
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.models.clinical import (
    DischargeCase,
    DischargeDocument,
    EvidenceCitation,
    ExtractedInstruction,
)
from app.models.enums import InstructionStatus

router = APIRouter(prefix="/evidence", tags=["evidence"])

CONTEXT_CHARS = 320


class EvidenceDetail(BaseModel):
    id: int
    instruction_id: int
    instruction_title: str
    instruction_type: str
    document_id: int
    document_filename: str
    page_number: int | None = None
    section_label: str | None = None
    quote: str
    validation_status: str
    validation_note: str | None = None
    context_before: str | None = None
    context_after: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    verification_explanation: str


_EXPLANATIONS = {
    "VERIFIED_EXACT": (
        "This quote was found character-for-character in the uploaded document."
    ),
    "VERIFIED_NORMALIZED": (
        "This quote matched the document after normalising spacing, case and "
        "punctuation."
    ),
    "NOT_FOUND": (
        "This quote could NOT be located in the uploaded document, so the "
        "instruction was not trusted and was sent for human review."
    ),
    "NOT_CHECKED": "This quote has not been checked against the source document.",
}


@router.get("/{evidence_id}", response_model=EvidenceDetail, summary="Inspect one citation")
def get_evidence(
    evidence_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EvidenceDetail:
    citation = db.get(EvidenceCitation, evidence_id)
    if citation is None:
        raise NotFoundError("Evidence record not found.")

    instruction = db.get(ExtractedInstruction, citation.instruction_id)
    if instruction is None:
        raise NotFoundError("Evidence record not found.")

    case = db.get(DischargeCase, instruction.case_id)
    if case is None:
        raise NotFoundError("Evidence record not found.")

    if current.is_patient:
        # Own records only, and only once the item is safe or human-approved.
        if case.patient_id != current.patient_id:
            raise NotFoundError("Evidence record not found.")
        if instruction.status not in (
            InstructionStatus.VALIDATED_SAFE,
            InstructionStatus.HUMAN_APPROVED,
        ):
            raise NotFoundError("Evidence record not found.")
    elif current.is_hospital_authority:
        assert_hospital_scope(current, case.hospital_id)

    document = db.get(DischargeDocument, citation.document_id)
    if document is None:
        raise NotFoundError("Source document not found.")

    before = after = None
    if citation.char_start is not None and citation.char_end is not None:
        text = document.extracted_text
        before = text[max(0, citation.char_start - CONTEXT_CHARS) : citation.char_start]
        after = text[citation.char_end : citation.char_end + CONTEXT_CHARS]

    return EvidenceDetail(
        id=citation.id,
        instruction_id=instruction.id,
        instruction_title=instruction.title,
        instruction_type=instruction.instruction_type.value,
        document_id=document.id,
        document_filename=document.original_filename,
        page_number=citation.page_number,
        section_label=citation.section_label,
        quote=citation.quote,
        validation_status=citation.validation_status.value,
        validation_note=citation.validation_note,
        context_before=before,
        context_after=after,
        char_start=citation.char_start,
        char_end=citation.char_end,
        verification_explanation=_EXPLANATIONS.get(
            citation.validation_status.value, "Unknown verification state."
        ),
    )


@router.get(
    "/instructions/{instruction_id}",
    response_model=list[EvidenceDetail],
    summary="All citations for one instruction",
)
def evidence_for_instruction(
    instruction_id: int,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EvidenceDetail]:
    instruction = db.get(ExtractedInstruction, instruction_id)
    if instruction is None:
        raise NotFoundError("Instruction not found.")
    return [
        get_evidence(citation.id, current, db) for citation in instruction.evidence
    ]
