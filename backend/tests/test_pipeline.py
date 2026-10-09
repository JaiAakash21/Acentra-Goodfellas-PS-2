"""Pipeline persistence, failure handling, idempotency and activation rules."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select

from app.agents.state import initial_state
from app.models.clinical import AgentRun, EvidenceCitation, ExtractedInstruction
from app.models.enums import (
    CaseStatus,
    ErrorCategory,
    InstructionStatus,
    ReviewStatus,
    RunStatus,
    TaskStatus,
)
from app.models.ops import Review
from app.models.tasks import CareTask
from app.services import pipeline_service
from tests.conftest import attach_document, make_case, make_hospital, make_patient


def run_for(db, case, document):
    return pipeline_service.execute_pipeline(
        db, case=case, document=document, actor_user_id=None, actor_role="TEST"
    )


def test_pipeline_persists_instructions_evidence_and_tasks(db, seeded):
    run = run_for(db, seeded["case_1"], seeded["doc_1"])

    assert run.status == RunStatus.COMPLETED_WITH_REVIEW
    assert run.instructions_extracted > 0
    assert run.error_category == ErrorCategory.NONE

    instructions = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id
        )
    ).scalars().all()
    assert len(instructions) == run.instructions_extracted

    # Every instruction carries a citation.
    for instruction in instructions:
        citations = db.execute(
            select(EvidenceCitation).where(
                EvidenceCitation.instruction_id == instruction.id
            )
        ).scalars().all()
        assert len(citations) >= 1
        assert citations[0].quote.strip()


def test_only_safe_instructions_produce_active_tasks(db, seeded):
    run = run_for(db, seeded["case_1"], seeded["doc_1"])

    flagged = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id,
            ExtractedInstruction.status == InstructionStatus.NEEDS_REVIEW,
        )
    ).scalars().all()
    assert len(flagged) == run.instructions_flagged

    for instruction in flagged:
        tasks = db.execute(
            select(CareTask).where(CareTask.instruction_id == instruction.id)
        ).scalars().all()
        for task in tasks:
            assert task.is_active is False
            assert task.status == TaskStatus.NEEDS_REVIEW
            assert task.requires_review is True


def test_flagged_instructions_create_open_reviews_with_reasons(db, seeded):
    run = run_for(db, seeded["case_2"], seeded["doc_2"])

    reviews = db.execute(
        select(Review).where(Review.case_id == seeded["case_2"].id)
    ).scalars().all()
    assert len(reviews) == run.instructions_flagged
    for review in reviews:
        assert review.status == ReviewStatus.OPEN
        assert review.review_reason.strip()
        assert review.reason_codes
        assert review.source_evidence_quote


def test_headings_are_filtered_and_never_become_instructions(db, seeded):
    run_for(db, seeded["case_1"], seeded["doc_1"])
    titles = [
        i.title.strip().lower()
        for i in db.execute(
            select(ExtractedInstruction).where(
                ExtractedInstruction.case_id == seeded["case_1"].id
            )
        ).scalars().all()
    ]
    for heading in ("discharge medications", "follow-up", "investigations",
                    "emergency warning signs", "diet", "activity", "wound care"):
        assert heading not in titles


def test_case_status_reflects_outcome(db, seeded):
    run_for(db, seeded["case_1"], seeded["doc_1"])
    db.refresh(seeded["case_1"])
    assert seeded["case_1"].status == CaseStatus.NEEDS_REVIEW


def test_rerunning_the_same_document_is_idempotent(db, seeded):
    first = run_for(db, seeded["case_1"], seeded["doc_1"])
    instruction_count = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id
        )
    ).scalars().all()

    second = run_for(db, seeded["case_1"], seeded["doc_1"])
    assert second.id == first.id

    after = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id
        )
    ).scalars().all()
    assert len(after) == len(instruction_count)

    runs = db.execute(
        select(AgentRun).where(AgentRun.case_id == seeded["case_1"].id)
    ).scalars().all()
    assert len(runs) == 1


def test_dates_resolve_from_stated_discharge_date(db, seeded):
    """'after 2 weeks' from a 2026-09-28 discharge resolves to 2026-10-12."""
    run_for(db, seeded["case_1"], seeded["doc_1"])
    db.refresh(seeded["case_1"])
    assert seeded["case_1"].discharge_date == date(2026, 9, 28)

    appointments = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id,
            ExtractedInstruction.instruction_type == "APPOINTMENT",
        )
    ).scalars().all()
    resolved = [a.resolved_date for a in appointments if a.resolved_date]
    assert date(2026, 10, 12) in resolved


def test_no_fallback_dates_when_document_has_no_discharge_date(db, seeded):
    """The ambiguous summary states no discharge date, so nothing is invented."""
    run_for(db, seeded["case_2"], seeded["doc_2"])
    db.refresh(seeded["case_2"])
    assert seeded["case_2"].discharge_date is None

    relative = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_2"].id,
            ExtractedInstruction.instruction_type == "APPOINTMENT",
        )
    ).scalars().all()
    for instruction in relative:
        if instruction.original_date_text and "soon" in instruction.original_date_text.lower():
            assert instruction.resolved_date is None


def test_extraction_unavailable_creates_no_tasks(db, seeded, monkeypatch):
    """With no engine configured the run fails safely and writes nothing."""
    monkeypatch.setattr(
        "app.core.config.Settings.effective_extraction_engine",
        property(lambda self: "unavailable"),
    )
    run = run_for(db, seeded["case_1"], seeded["doc_1"])

    assert run.status == RunStatus.FAILED
    assert run.error_category == ErrorCategory.EXTRACTION_UNAVAILABLE
    assert db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id
        )
    ).scalars().all() == []
    assert db.execute(
        select(CareTask).where(CareTask.case_id == seeded["case_1"].id)
    ).scalars().all() == []
    db.refresh(seeded["case_1"])
    assert seeded["case_1"].status == CaseStatus.FAILED


def test_malformed_extraction_creates_no_tasks(db, seeded, monkeypatch):
    """A garbage model response must not produce a single active task."""
    from app.agents import graph as graph_module

    def broken_extract(state):
        return {"extraction": {"items": [{"not": "valid"}]}, "stage": "EXTRACT"}

    monkeypatch.setattr(graph_module, "node_extract", broken_extract)
    graph_module._compiled = None  # force a rebuild with the patched node

    try:
        run = run_for(db, seeded["case_1"], seeded["doc_1"])
        assert run.status == RunStatus.FAILED
        assert run.error_category == ErrorCategory.EXTRACTION_MALFORMED
        assert db.execute(
            select(CareTask).where(CareTask.case_id == seeded["case_1"].id)
        ).scalars().all() == []
    finally:
        graph_module._compiled = None


def test_graph_stops_at_fail_without_running_later_nodes(seeded, db):
    """A failed ingest must not reach extraction, coordination or language."""
    from app.agents.graph import run_pipeline

    state = initial_state(
        run_id=1, run_uid="t", case_id=1, patient_id=1, hospital_id=1, document_id=1,
        document_text="too short", section_map=[], timezone="Asia/Kolkata",
        engine="heuristic",
    )
    final = run_pipeline(state)
    assert final["status"] == RunStatus.FAILED.value
    assert final["error_category"] == ErrorCategory.DOCUMENT_UNREADABLE.value
    assert final["drafts"] == []
    assert final["instructions_extracted"] == 0


def test_concurrent_run_is_rejected(db, seeded):
    """A second run while one is in flight raises rather than double-writing."""
    from app.core.errors import ConflictError
    from app.models.enums import RunStage

    db.add(
        AgentRun(
            run_uid="inflight",
            case_id=seeded["case_1"].id,
            document_id=seeded["doc_1"].id,
            status=RunStatus.RUNNING,
            stage=RunStage.EXTRACT,
            extraction_engine="heuristic",
        )
    )
    db.commit()

    with pytest.raises(ConflictError):
        run_for(db, seeded["case_1"], seeded["doc_1"])


def test_patient_friendly_text_preserves_drug_and_dose(db, seeded):
    run_for(db, seeded["case_1"], seeded["doc_1"])
    medications = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id,
            ExtractedInstruction.instruction_type == "MEDICATION",
        )
    ).scalars().all()
    assert medications

    for instruction in medications:
        simplified = instruction.simplified_text or {}
        drug = (instruction.payload or {}).get("drug_name")
        dose = (instruction.payload or {}).get("dose_text")
        assert set(simplified).issuperset({"en", "ta", "hi"})
        for lang, text in simplified.items():
            # Drug names and doses are copied verbatim into every language.
            assert drug in text, f"{drug} missing from {lang}: {text}"
            if dose:
                assert dose in text


def test_original_wording_is_always_kept(db, seeded):
    run_for(db, seeded["case_1"], seeded["doc_1"])
    instructions = db.execute(
        select(ExtractedInstruction).where(
            ExtractedInstruction.case_id == seeded["case_1"].id
        )
    ).scalars().all()
    for instruction in instructions:
        assert instruction.raw_text.strip()
        assert instruction.evidence
        assert instruction.evidence[0].quote.strip()
