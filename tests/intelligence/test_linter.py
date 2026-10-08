import pytest
from carebridge.intelligence.models import Instruction, InstructionType
from carebridge.intelligence.linter import lint_instructions

def test_lint_evidence():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt",
        original_text="See Dr.", source_page=None, source_span=None
    )
    result = lint_instructions([inst])[0]
    assert result.evidence_valid is False
    assert result.requires_review is True
    assert "Missing source evidence." in result.reasons

def test_lint_completeness():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.UNKNOWN, title="", original_text="", confidence=1.0
    )
    result = lint_instructions([inst])[0]
    assert result.completeness == "INCOMPLETE"
    assert result.requires_review is True

def test_lint_actionability():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.UNKNOWN, title="Info", original_text="Patient has hypertension.", confidence=1.0, source_page=1, source_span=(0,10)
    )
    result = lint_instructions([inst])[0]
    assert result.actionability == "NON_ACTIONABLE"

def test_lint_date_integrity():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up soon.", confidence=1.0, source_page=1, source_span=(0,10)
    )
    result = lint_instructions([inst])[0]
    assert result.date_integrity == "INVALID"
    assert result.requires_review is True

def test_lint_conflicts():
    inst1 = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 5 days", relative_days=5, source_page=1, source_span=(0,10))
    inst2 = Instruction(id="2", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 30 days", relative_days=30, source_page=1, source_span=(10,20))
    results = lint_instructions([inst1, inst2])
    assert results[0].conflict_status == "CONFLICT"
    assert results[1].conflict_status == "CONFLICT"
    assert results[0].requires_review is True

def test_lint_duplicates():
    inst1 = Instruction(id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 5 days", relative_days=5, source_page=1, source_span=(0,10))
    inst2 = Instruction(id="2", case_id="C1", type=InstructionType.APPOINTMENT, title="Follow up", original_text="in 5 days too", relative_days=5, source_page=1, source_span=(10,20))
    results = lint_instructions([inst1, inst2])
    assert results[0].duplicate_status == "DUPLICATE"
    assert results[1].duplicate_status == "DUPLICATE"

def test_lint_instruction_integrity():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.APPOINTMENT, title="Appt", original_text="Follow up in 5 days", patient_text="See doc in 10 days", source_page=1, source_span=(0,10)
    )
    result = lint_instructions([inst])[0]
    assert result.instruction_integrity == "FAIL"
    assert result.requires_review is True

def test_lint_clinical_sensitivity():
    inst = Instruction(
        id="1", case_id="C1", type=InstructionType.MEDICATION, title="Med", original_text="continue previous regimen", source_page=1, source_span=(0,10)
    )
    result = lint_instructions([inst])[0]
    assert result.clinical_sensitivity == "HIGH"
    assert result.requires_review is True
