import pytest
from carebridge.intelligence.models import Instruction, InstructionType, ExtractedPage
from carebridge.intelligence.linter import lint_instructions

def build_inst(type_, orig_text, title="Test", **kwargs):
    kw = {
        "id": "1", "case_id": "C1", "type": type_, "title": title, "original_text": orig_text,
        "source_page": 1, "source_span": (0, len(orig_text))
    }
    kw.update(kwargs)
    return Instruction(**kw)

def build_pages(text):
    return [ExtractedPage(page_number=1, text=text)]

def lint_one(inst):
    return lint_instructions([inst], build_pages(inst.original_text))[0]

# --- Completeness ---
def test_complete_appointment():
    res = lint_one(build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology within 14 days."))
    assert res.completeness == "COMPLETE"

def test_appointment_missing_target():
    res = lint_one(build_inst(InstructionType.APPOINTMENT, "Follow up within 14 days."))
    assert res.completeness == "INCOMPLETE"
    assert res.requires_review is True

def test_complete_test():
    res = lint_one(build_inst(InstructionType.TEST, "CBC in 5 days."))
    assert res.completeness == "COMPLETE"

def test_test_missing_name():
    res = lint_one(build_inst(InstructionType.TEST, "Get the test done."))
    assert res.completeness == "INCOMPLETE"

def test_complete_referral():
    res = lint_one(build_inst(InstructionType.REFERRAL, "Arrange physiotherapy next week."))
    assert res.completeness == "COMPLETE"
    # Note: date_integrity will flag it as NEEDS_REVIEW, but completeness is COMPLETE.

def test_referral_next_week():
    res = lint_one(build_inst(InstructionType.REFERRAL, "Arrange physiotherapy next week.", relative_text="next week"))
    assert res.date_integrity == "NEEDS_REVIEW"

def test_medication_missing_identity():
    res = lint_one(build_inst(InstructionType.MEDICATION, "Continue prescribed medication."))
    assert res.completeness == "INCOMPLETE"

def test_non_actionable_statement():
    res = lint_one(build_inst(InstructionType.INSTRUCTION, "Patient tolerated procedure well."))
    assert res.actionability == "NON_ACTIONABLE"

def test_actionable_care_instruction():
    res = lint_one(build_inst(InstructionType.INSTRUCTION, "Keep the wound clean and dry."))
    assert res.actionability == "ACTIONABLE"

def test_warning_condition():
    res = lint_one(build_inst(InstructionType.WARNING, "If dizziness worsens, contact your care team."))
    assert res.clinical_sensitivity == "HIGH"
    assert res.requires_review is True

# --- Date integrity ---
def test_date_within_14_days():
    res = lint_one(build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology within 14 days.", relative_days=14))
    assert res.date_integrity == "VALID"

def test_date_5_days():
    res = lint_one(build_inst(InstructionType.TEST, "CBC in 5 days.", relative_days=5))
    assert res.date_integrity == "VALID"

def test_date_soon():
    res = lint_one(build_inst(InstructionType.APPOINTMENT, "Follow up soon."))
    assert res.date_integrity == "INVALID"
    assert res.requires_review is True

# --- Conflicts & Duplicates ---
def test_conflict_continue_stop():
    inst1 = build_inst(InstructionType.MEDICATION, "Continue aspirin 75 mg daily.", title="Aspirin")
    inst2 = build_inst(InstructionType.MEDICATION, "Stop aspirin immediately.", id="2", title="Aspirin Stop")
    pages = build_pages("Continue aspirin 75 mg daily. Stop aspirin immediately.")
    inst2.source_span = (30, 30+25) # just dummy
    results = lint_instructions([inst1, inst2], pages)
    assert results[0].conflict_status == "CONFLICT"
    assert results[1].conflict_status == "CONFLICT"

def test_conflict_appointment_timing():
    inst1 = build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology in 5 days.", title="Cardiology", relative_days=5)
    inst2 = build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology in 30 days.", id="2", title="Cardiology", relative_days=30)
    pages = build_pages("Follow up with cardiology in 5 days. Follow up with cardiology in 30 days.")
    inst2.source_span = (37, 37+37)
    results = lint_instructions([inst1, inst2], pages)
    assert results[0].conflict_status == "CONFLICT"
    assert results[1].conflict_status == "CONFLICT"

def test_unrelated_no_conflict():
    inst1 = build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology in 5 days.", title="Cardiology", relative_days=5)
    inst2 = build_inst(InstructionType.APPOINTMENT, "Follow up with neurology in 5 days.", id="2", title="Neurology", relative_days=5)
    pages = build_pages("Follow up with cardiology in 5 days. Follow up with neurology in 5 days.")
    inst2.source_span = (37, 37+35)
    results = lint_instructions([inst1, inst2], pages)
    assert results[0].conflict_status == "NONE"
    assert results[1].conflict_status == "NONE"

def test_exact_duplicate():
    inst1 = build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology in 5 days.", title="Cardiology", relative_days=5)
    inst2 = build_inst(InstructionType.APPOINTMENT, "Follow up with cardiology in 5 days.", id="2", title="Cardiology", relative_days=5)
    pages = build_pages("Follow up with cardiology in 5 days. Follow up with cardiology in 5 days.")
    inst2.source_span = (37, 37+36)
    results = lint_instructions([inst1, inst2], pages)
    assert results[0].duplicate_status == "DUPLICATE"
    assert results[1].duplicate_status == "DUPLICATE"
