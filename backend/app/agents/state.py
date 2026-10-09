"""Typed state carried through the LangGraph pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, TypedDict

from app.intelligence.extraction_schema import ExtractedItem, ExtractionResult
from app.models.enums import ErrorCategory, RunStage, RunStatus


@dataclass
class InstructionDraft:
    """One instruction as it travels from extraction to persistence."""

    item: ExtractedItem
    resolved_date: date | None = None
    resolved_time: Any = None
    date_method: str = "UNRESOLVED"
    date_note: str | None = None
    original_date_text: str | None = None
    is_safe: bool = False
    is_structural_heading: bool = False
    review_reason: str = ""
    reason_codes: list[str] = field(default_factory=list)
    triggered_rule: str | None = None
    evidence_status: str = "NOT_CHECKED"
    evidence_note: str | None = None
    evidence_span: tuple[int, int] | None = None
    section_label: str | None = None
    page_number: int | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    simplified: dict[str, str] = field(default_factory=dict)
    simplification_engine: str | None = None
    dedupe_key: str = ""


class PipelineState(TypedDict, total=False):
    """LangGraph channel. Every node reads and returns a partial of this."""

    # Inputs
    run_id: int
    run_uid: str
    case_id: int
    patient_id: int
    hospital_id: int
    document_id: int
    document_text: str
    section_map: list[dict[str, Any]]
    timezone: str
    engine: str

    # Progress
    stage: str
    status: str
    error_category: str
    error_message: str | None
    attempt_count: int
    model_name: str | None
    stage_history: list[dict[str, Any]]

    # Working data
    extraction: ExtractionResult | None
    drafts: list[InstructionDraft]
    reference_date: date | None
    document_facts: dict[str, Any]

    # Outcomes
    instructions_extracted: int
    instructions_safe: int
    instructions_flagged: int
    headings_filtered: int
    tasks_created: int
    reviews_created: int
    finished_at: datetime | None


def initial_state(
    *,
    run_id: int,
    run_uid: str,
    case_id: int,
    patient_id: int,
    hospital_id: int,
    document_id: int,
    document_text: str,
    section_map: list[dict[str, Any]],
    timezone: str,
    engine: str,
) -> PipelineState:
    return PipelineState(
        run_id=run_id,
        run_uid=run_uid,
        case_id=case_id,
        patient_id=patient_id,
        hospital_id=hospital_id,
        document_id=document_id,
        document_text=document_text,
        section_map=section_map,
        timezone=timezone,
        engine=engine,
        stage=RunStage.QUEUED.value,
        status=RunStatus.PENDING.value,
        error_category=ErrorCategory.NONE.value,
        error_message=None,
        attempt_count=0,
        model_name=None,
        stage_history=[],
        extraction=None,
        drafts=[],
        reference_date=None,
        document_facts={},
        instructions_extracted=0,
        instructions_safe=0,
        instructions_flagged=0,
        headings_filtered=0,
        tasks_created=0,
        reviews_created=0,
        finished_at=None,
    )
