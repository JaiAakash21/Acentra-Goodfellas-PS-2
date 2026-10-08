import pytest
from carebridge.intelligence.models import Instruction, InstructionType
from carebridge.intelligence.integrity import validate_instruction_integrity

def build_instruction(orig: str, pat: str) -> Instruction:
    return Instruction(
        id="test",
        case_id="case",
        type=InstructionType.INSTRUCTION,
        title="Test",
        original_text=orig,
        patient_text=pat,
        confidence=1.0
    )

# --- PASSING TESTS ---

def test_semantic_preservation():
    inst = build_instruction("Follow up with cardiology within 14 days.", "Please arrange a cardiology appointment within 14 days.")
    res = validate_instruction_integrity(inst)
    assert res.passed is True

def test_harmless_wording_change():
    inst = build_instruction("If dizziness worsens, contact your care team.", "If your dizziness becomes worse, contact your care team.")
    res = validate_instruction_integrity(inst)
    assert res.passed is True

def test_medication_dose_frequency_preservation():
    inst = build_instruction("Take aspirin 75 mg once daily.", "Take aspirin 75 mg every day.")
    res = validate_instruction_integrity(inst)
    assert res.passed is True

def test_implicit_medication_preservation():
    inst = build_instruction("Continue the prescribed medication.", "Continue the medication that was prescribed.")
    res = validate_instruction_integrity(inst)
    assert res.passed is True

def test_next_week_preservation():
    inst = build_instruction("Arrange physiotherapy next week.", "Arrange physiotherapy next week.")
    res = validate_instruction_integrity(inst)
    assert res.passed is True

# --- FAILING TESTS ---

def test_dose_changed():
    inst = build_instruction("Take aspirin 75 mg once daily.", "Take aspirin 150 mg once daily.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Number mismatch" in str(res.violations)

def test_frequency_changed():
    inst = build_instruction("Take aspirin 75 mg twice daily.", "Take aspirin 75 mg once daily.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Number mismatch" in str(res.violations)

def test_quantity_duration_changed():
    inst = build_instruction("Continue for 7 days.", "Continue for 14 days.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Number mismatch" in str(res.violations)

def test_date_changed():
    inst = build_instruction("Return on 15 October.", "Return on 20 October.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False

def test_relative_timing_changed():
    inst = build_instruction("Follow up within 14 days.", "Follow up within 7 days.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False

def test_negation_removed():
    inst = build_instruction("Do not stop the medication.", "Stop the medication.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Negation mismatch" in str(res.violations)

def test_condition_removed():
    inst = build_instruction("If dizziness worsens, contact your care team.", "Contact your care team.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Conditional mismatch" in str(res.violations)

def test_medication_invented():
    inst = build_instruction("Continue prescribed medication.", "Continue aspirin 75 mg daily.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False

def test_provider_changed():
    inst = build_instruction("Follow up with cardiology.", "Follow up with neurology.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Critical term mismatch" in str(res.violations)

def test_next_week_invented_date():
    inst = build_instruction("Follow up next week.", "Follow up next Monday.")
    res = validate_instruction_integrity(inst)
    assert res.passed is False
    assert "Critical term mismatch" in str(res.violations) # "monday" is a critical term
