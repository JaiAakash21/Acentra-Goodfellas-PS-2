import pytest
from carebridge.intelligence.models import Instruction, InstructionType
from carebridge.intelligence.linter import lint_instructions

def test_lint_evidence():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt",
        original_text="See Dr.", source_page=None, source_span=None
    )
    result = lint_instructions([inst], [])[0]
    assert result.evidence_valid is False
    assert result.requires_review is True
    assert "Evidence anchor could not be validated." in result.reasons

def test_lint_actionability():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.UNKNOWN, title="Info", original_text="Patient has hypertension.", confidence=1.0, source_page=1, source_span=(0,25)
    )
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Patient has hypertension.")]
    result = lint_instructions([inst], pages)[0]
    assert result.actionability == "NON_ACTIONABLE"

def test_lint_date_integrity():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up soon.", confidence=1.0, source_page=1, source_span=(0,15)
    )
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Follow up soon.")]
    result = lint_instructions([inst], pages)[0]
    assert result.date_integrity == "INVALID"
    assert result.requires_review is True

def test_lint_date_integrity_relative_text():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.REFERRAL, title="Physio", original_text="next week", relative_text="next week", confidence=1.0, source_page=1, source_span=(0,9)
    )
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="next week")]
    result = lint_instructions([inst], pages)[0]
    assert result.date_integrity == "NEEDS_REVIEW"
    assert result.requires_review is True

def test_lint_conflicts():
    inst1 = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 5 days", relative_days=5, source_page=1, source_span=(0,9))
    inst2 = Instruction(id="2", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 30 days", relative_days=30, source_page=1, source_span=(10,20))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="in 5 days in 30 days")]
    results = lint_instructions([inst1, inst2], pages)
    assert results[0].conflict_status == "CONFLICT"
    assert results[1].conflict_status == "CONFLICT"
    assert results[0].requires_review is True

def test_lint_duplicates():
    inst1 = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 5 days", relative_days=5, source_page=1, source_span=(0,9))
    inst2 = Instruction(id="2", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 5 days too", relative_days=5, source_page=1, source_span=(10,23))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="in 5 days in 5 days too")]
    results = lint_instructions([inst1, inst2], pages)
    assert results[0].duplicate_status == "DUPLICATE"
    assert results[1].duplicate_status == "DUPLICATE"

def test_lint_clinical_sensitivity():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.MEDICATION, title="Med", original_text="continue previous regimen", source_page=1, source_span=(0,25)
    )
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="continue previous regimen")]
    result = lint_instructions([inst], pages)[0]
    assert result.clinical_sensitivity == "HIGH"
    assert result.requires_review is True

def test_lint_evidence_exact_match():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up with cardiology within 14 days.", source_page=1, source_span=(0, 41))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology within 14 days.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is True

def test_lint_evidence_partial_original_text_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up with cardiology", source_page=1, source_span=(0, 41))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology within 14 days.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False
    assert result.requires_review is True

def test_lint_evidence_wrong_text_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up with neurology within 14 days.", source_page=1, source_span=(0, 41))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology within 14 days.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False

def test_lint_evidence_harmless_whitespace_passes():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up with cardiology within 14 days.", source_page=1, source_span=(0, 41))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology\nwithin 14 days.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is True

def test_lint_evidence_negation_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.MEDICATION, title="Med", original_text="Stop the medication.", source_page=1, source_span=(0, 26))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Do not stop the medication.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False

def test_lint_evidence_number_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.MEDICATION, title="Med", original_text="Take 1 tablet daily.", source_page=1, source_span=(0, 20))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Take 2 tablets daily.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False

def test_lint_evidence_duration_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up within 7 days.", source_page=1, source_span=(0, 25))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Follow up within 14 days.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False

def test_lint_evidence_medication_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.MEDICATION, title="Med", original_text="Continue aspirin 150 mg daily.", source_page=1, source_span=(0, 29))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="Continue aspirin 75 mg daily.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False

def test_lint_evidence_conditional_fails():
    inst = Instruction(id="1", case_id="C1", type=InstructionType.WARNING, title="Warn", original_text="Contact your care team.", source_page=1, source_span=(0, 45))
    from carebridge.intelligence.models import ExtractedPage
    pages = [ExtractedPage(page_number=1, text="If dizziness worsens, contact your care team.")]
    result = lint_instructions([inst], pages)[0]
    assert result.evidence_valid is False
