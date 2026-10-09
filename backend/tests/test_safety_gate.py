"""Deterministic safety gate, date resolution and evidence verification.

These are pure-function tests: no database, no model, no network. They are the
rules a patient's safety actually rests on, so they are tested directly.
"""

from __future__ import annotations

from datetime import date

import pytest

from app.agents import date_rules, safety_gate
from app.agents.date_rules import DateResolution
from app.intelligence.extraction_schema import (
    AppointmentDetail,
    CareDetail,
    ExtractedItem,
    MedicationDetail,
    SourceEvidence,
    TestDetail,
    WarningSignDetail,
)
from app.models.enums import (
    DateResolutionMethod,
    EvidenceValidation,
    ReviewReasonCode,
)

DOC = (
    "DISCHARGE MEDICATIONS\n"
    "- Tab. Aspirin 75 mg PO once daily after food for 30 days\n"
    "- Tab. Metoprolol 25 mg PO twice daily after food for 30 days\n"
    "FOLLOW-UP\n"
    "- Review in cardiology OPD after 2 weeks\n"
)

UNRESOLVED = DateResolution(
    resolved_date=None,
    resolved_time=None,
    method=DateResolutionMethod.UNRESOLVED,
    original_text=None,
    note=None,
)
RESOLVED = DateResolution(
    resolved_date=date(2026, 10, 12),
    resolved_time=None,
    method=DateResolutionMethod.EXPLICIT,
    original_text="12 Oct 2026",
    note=None,
)


def med_item(
    *,
    drug="Aspirin",
    dose="75 mg",
    freq="once daily",
    duration="for 30 days",
    quote="- Tab. Aspirin 75 mg PO once daily after food for 30 days",
    confidence=0.9,
    stop=False,
    title=None,
    raw=None,
) -> ExtractedItem:
    return ExtractedItem(
        instruction_type="MEDICATION",
        title=title or f"{drug} {dose or ''}".strip(),
        raw_text=raw or quote,
        confidence=confidence,
        evidence=SourceEvidence(quote=quote),
        medication=MedicationDetail(
            drug_name=drug,
            dose_text=dose,
            frequency_text=freq,
            duration_text=duration,
            is_stop_instruction=stop,
        ),
    )


def evaluate(item, *, resolution=UNRESOLVED, siblings=None, doc=DOC):
    return safety_gate.evaluate(
        item, document_text=doc, resolution=resolution, siblings=siblings or [item]
    )


# --- Evidence --------------------------------------------------------------


def test_exact_quote_is_verified():
    status, note, span = safety_gate.verify_evidence(
        "- Tab. Aspirin 75 mg PO once daily after food for 30 days", DOC
    )
    assert status == EvidenceValidation.VERIFIED_EXACT
    assert span is not None and DOC[span[0] : span[1]].startswith("- Tab. Aspirin")


def test_whitespace_and_case_differences_verify_as_normalized():
    status, _, _ = safety_gate.verify_evidence(
        "tab.   ASPIRIN 75 mg   PO once daily after food for 30 days", DOC
    )
    assert status == EvidenceValidation.VERIFIED_NORMALIZED


def test_invented_quote_is_not_found():
    status, _, _ = safety_gate.verify_evidence(
        "Tab. Warfarin 5 mg once daily for 90 days", DOC
    )
    assert status == EvidenceValidation.NOT_FOUND


def test_item_with_unverifiable_evidence_is_flagged():
    item = med_item(quote="Tab. Warfarin 5 mg once daily", drug="Warfarin")
    result = evaluate(item)
    assert result.is_safe is False
    assert ReviewReasonCode.EVIDENCE_NOT_VERIFIED.value in result.reason_codes


def test_model_claiming_verification_does_not_count():
    """Only verify_evidence decides; a confident item with a bad quote fails."""
    item = med_item(quote="This quote is definitely in the document", confidence=1.0)
    result = evaluate(item)
    assert result.is_safe is False
    assert ReviewReasonCode.EVIDENCE_NOT_VERIFIED.value in result.reason_codes


# --- Structural headings ---------------------------------------------------


@pytest.mark.parametrize(
    "heading",
    ["DAY 1", "Discharge Summary", "MEDICATION SCHEDULE", "Emergency Warning Signs",
     "FOLLOW-UP", "Investigations", "day 3"],
)
def test_structural_headings_never_become_tasks(heading):
    item = ExtractedItem(
        instruction_type="GENERAL_CARE",
        title=heading,
        raw_text=heading,
        confidence=0.95,
        evidence=SourceEvidence(quote="DISCHARGE MEDICATIONS"),
        care=CareDetail(instruction_text=heading),
    )
    result = evaluate(item)
    assert result.is_structural_heading is True
    assert result.is_safe is False
    assert ReviewReasonCode.STRUCTURAL_HEADING.value in result.reason_codes


# --- Medication field rules ------------------------------------------------


def test_complete_medication_is_safe():
    result = evaluate(med_item())
    assert result.is_safe is True
    assert result.findings == []


def test_missing_dose_is_flagged():
    item = med_item(dose=None, quote="- Tab. Aspirin PO once daily for 30 days")
    result = evaluate(item, doc=DOC + "- Tab. Aspirin PO once daily for 30 days\n")
    assert ReviewReasonCode.MISSING_DOSE.value in result.reason_codes
    assert result.is_safe is False


def test_missing_frequency_is_flagged():
    item = med_item(freq=None, quote="- Tab. Aspirin 75 mg PO for 30 days")
    result = evaluate(item, doc=DOC + "- Tab. Aspirin 75 mg PO for 30 days\n")
    assert ReviewReasonCode.MISSING_FREQUENCY.value in result.reason_codes


def test_missing_duration_is_flagged():
    item = med_item(duration=None, quote="- Tab. Aspirin 75 mg PO once daily")
    result = evaluate(item, doc=DOC + "- Tab. Aspirin 75 mg PO once daily\n")
    assert ReviewReasonCode.MISSING_DURATION.value in result.reason_codes


def test_stop_instruction_is_always_escalated():
    quote = "- Stop Aspirin"
    item = med_item(
        drug="Aspirin", dose=None, freq=None, duration=None, quote=quote, stop=True
    )
    result = evaluate(item, doc=DOC + quote + "\n")
    assert result.is_safe is False
    assert ReviewReasonCode.CLINICALLY_SENSITIVE.value in result.reason_codes
    # A stop instruction is not penalised for lacking a dose or schedule.
    assert ReviewReasonCode.MISSING_DOSE.value not in result.reason_codes


def test_high_risk_drug_is_always_escalated():
    quote = "- Inj. Insulin 10 units subcutaneous twice daily for 30 days"
    item = med_item(
        drug="Insulin", dose="10 units", freq="twice daily", duration="for 30 days", quote=quote
    )
    result = evaluate(item, doc=DOC + quote + "\n")
    assert result.is_safe is False
    assert ReviewReasonCode.CLINICALLY_SENSITIVE.value in result.reason_codes


# --- Ambiguity and conflict ------------------------------------------------


@pytest.mark.parametrize(
    "phrase",
    ["as advised", "as directed", "as before", "continue same", "as needed",
     "usual dose", "titrate", "as tolerated"],
)
def test_ambiguous_wording_is_flagged(phrase):
    quote = f"- Continue medication {phrase}"
    item = med_item(
        drug="Metformin", dose="500 mg", freq="once daily", duration="for 30 days",
        quote=quote, raw=quote,
    )
    result = evaluate(item, doc=DOC + quote + "\n")
    assert ReviewReasonCode.AMBIGUOUS_WORDING.value in result.reason_codes


def test_stop_and_continue_same_drug_is_a_conflict():
    stop_quote = "- Stop Glimepiride"
    cont_quote = "- Continue Glimepiride at the previous dose"
    doc = DOC + stop_quote + "\n" + cont_quote + "\n"
    stop = med_item(drug="Glimepiride", dose=None, freq=None, duration=None,
                    quote=stop_quote, stop=True)
    cont = med_item(drug="Glimepiride", dose=None, freq=None, duration=None,
                    quote=cont_quote, stop=False)
    for item in (stop, cont):
        result = evaluate(item, siblings=[stop, cont], doc=doc)
        assert ReviewReasonCode.CONFLICTING_INSTRUCTION.value in result.reason_codes


def test_same_drug_with_two_doses_is_a_conflict():
    q1 = "- Tab. Amlodipine 5 mg once daily for 30 days"
    q2 = "- Tab. Amlodipine 10 mg once daily for 30 days"
    doc = DOC + q1 + "\n" + q2 + "\n"
    a = med_item(drug="Amlodipine", dose="5 mg", quote=q1)
    b = med_item(drug="Amlodipine", dose="10 mg", quote=q2)
    result = evaluate(a, siblings=[a, b], doc=doc)
    assert ReviewReasonCode.CONFLICTING_INSTRUCTION.value in result.reason_codes


def test_unsupported_interpretation_is_flagged():
    quote = "- Tab. Aspirin 75 mg once daily for 30 days"
    item = med_item(
        quote=quote,
        raw="This likely means your heart is weak, so you should increase the dose.",
    )
    result = evaluate(item)
    assert ReviewReasonCode.UNSUPPORTED_INTERPRETATION.value in result.reason_codes


def test_low_confidence_is_flagged():
    result = evaluate(med_item(confidence=0.4))
    assert ReviewReasonCode.LOW_CONFIDENCE.value in result.reason_codes


def test_confidence_at_threshold_is_not_flagged():
    result = evaluate(med_item(confidence=safety_gate.LOW_CONFIDENCE_THRESHOLD))
    assert ReviewReasonCode.LOW_CONFIDENCE.value not in result.reason_codes


# --- Dates -----------------------------------------------------------------


def test_appointment_without_date_is_flagged():
    quote = "- Review in cardiology OPD after 2 weeks"
    item = ExtractedItem(
        instruction_type="APPOINTMENT",
        title="Cardiology review",
        raw_text=quote,
        confidence=0.9,
        evidence=SourceEvidence(quote=quote),
        appointment=AppointmentDetail(purpose="Cardiology review", specialty_text="cardiology"),
    )
    result = evaluate(item, resolution=UNRESOLVED)
    assert ReviewReasonCode.MISSING_DATE.value in result.reason_codes


def test_appointment_with_resolved_date_is_safe():
    quote = "- Review in cardiology OPD after 2 weeks"
    item = ExtractedItem(
        instruction_type="APPOINTMENT",
        title="Cardiology review",
        raw_text=quote,
        confidence=0.9,
        evidence=SourceEvidence(quote=quote),
        appointment=AppointmentDetail(purpose="Cardiology review", specialty_text="cardiology"),
    )
    result = evaluate(item, resolution=RESOLVED)
    assert result.is_safe is True


def test_warning_sign_does_not_need_a_date():
    quote = "- Tab. Aspirin 75 mg PO once daily after food for 30 days"
    item = ExtractedItem(
        instruction_type="WARNING_SIGN",
        title="Chest pain",
        raw_text="If you develop chest pain, call emergency services",
        confidence=0.9,
        evidence=SourceEvidence(quote=quote),
        warning_sign=WarningSignDetail(sign_text="If you develop chest pain"),
    )
    result = evaluate(item, resolution=UNRESOLVED)
    assert ReviewReasonCode.MISSING_DATE.value not in result.reason_codes


# --- Date resolution ladder ------------------------------------------------


def test_explicit_iso_date():
    r = date_rules.resolve("2026-10-12", reference_date=None)
    assert r.resolved_date == date(2026, 10, 12)
    assert r.method == DateResolutionMethod.EXPLICIT


def test_explicit_day_month_year():
    r = date_rules.resolve("12 Oct 2026", reference_date=None)
    assert r.resolved_date == date(2026, 10, 12)


def test_unambiguous_numeric_date_is_day_first():
    r = date_rules.resolve("14/10/2026", reference_date=None)
    assert r.resolved_date == date(2026, 10, 14)
    assert r.is_ambiguous is False


def test_genuinely_ambiguous_numeric_date_is_unresolved():
    """05/06/2026 could be 5 June or 6 May; we refuse to pick silently."""
    r = date_rules.resolve("05/06/2026", reference_date=None)
    assert r.is_ambiguous is True
    assert r.resolved_date is None


def test_relative_date_from_stated_discharge_date():
    r = date_rules.resolve("after 2 weeks", reference_date=date(2026, 9, 28))
    assert r.resolved_date == date(2026, 10, 12)
    assert r.method == DateResolutionMethod.RELATIVE_FROM_REFERENCE


def test_relative_date_without_reference_is_unresolved():
    """The crucial no-fallback case: no discharge date means no invented date."""
    r = date_rules.resolve("after 2 weeks", reference_date=None)
    assert r.resolved_date is None
    assert r.method == DateResolutionMethod.UNRESOLVED
    assert "no discharge or reference date" in (r.note or "")


@pytest.mark.parametrize(
    "phrase", ["soon", "as advised", "when convenient", "periodically", "later"]
)
def test_vague_timing_is_never_resolved(phrase):
    r = date_rules.resolve(phrase, reference_date=date(2026, 9, 28))
    assert r.resolved_date is None
    assert r.is_vague is True


def test_section_date_is_inherited_when_instruction_has_none():
    r = date_rules.resolve(
        None, reference_date=date(2026, 9, 28), section_date=date(2026, 10, 1),
        section_label="DAY 3",
    )
    assert r.resolved_date == date(2026, 10, 1)
    assert r.method == DateResolutionMethod.SECTION_INHERITED


def test_explicit_date_beats_section_date():
    r = date_rules.resolve(
        "2026-10-20", reference_date=date(2026, 9, 28), section_date=date(2026, 10, 1)
    )
    assert r.resolved_date == date(2026, 10, 20)
    assert r.method == DateResolutionMethod.EXPLICIT


def test_no_date_text_and_no_section_stays_unresolved():
    r = date_rules.resolve(None, reference_date=date(2026, 9, 28))
    assert r.resolved_date is None
    assert r.method == DateResolutionMethod.UNRESOLVED


def test_ingestion_date_is_never_used_as_reference():
    """parse_document_date only reads what the document says."""
    assert date_rules.parse_document_date(None) is None
    assert date_rules.parse_document_date("") is None
    assert date_rules.parse_document_date("not a date") is None


def test_within_window_resolves_to_end_and_says_so():
    r = date_rules.resolve("within 2 weeks", reference_date=date(2026, 9, 28))
    assert r.resolved_date == date(2026, 10, 12)
    assert "within" in (r.note or "").lower()


def test_time_parsing():
    assert date_rules.parse_time("10:30 am") is not None
    assert date_rules.parse_time("at 3 pm").hour == 15
    assert date_rules.parse_time("no time here") is None
