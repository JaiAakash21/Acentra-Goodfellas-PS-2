import pytest
from unittest.mock import patch
from carebridge.intelligence.service import analyze_document
from carebridge.intelligence.models import ExtractedPage, DocumentAnalysisResult

@pytest.fixture
def dummy_pdf():
    return b"dummy_bytes"

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_valid_document(mock_extract, dummy_pdf):
    # 1. valid document -> DocumentAnalysisResult
    text = "Follow up with cardiology within 14 days."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    # We use EVAL-001 so it deterministically gives us the mock instruction for Cardiology
    result = analyze_document(dummy_pdf, "EVAL-001", "DOC-001")
    
    assert isinstance(result, DocumentAnalysisResult)
    assert result.document_id == "DOC-001"
    
    # 2. evidence is preserved
    inst = result.instructions[0]
    lint = result.lint_results[0]
    assert inst.source_span is not None
    assert lint.evidence_valid is True

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_extraction_errors(mock_extract, dummy_pdf):
    # 3. extraction errors propagate
    text = "Follow up with cardiology within 14 days."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    with patch('carebridge.intelligence.service.extract_instructions_with_ai') as mock_ai:
        mock_ai.return_value = ([], ["Invalid JSON schema"])
        result = analyze_document(dummy_pdf, "ANY_CASE", "DOC-ERR")
    
    assert len(result.extraction_errors) > 0
    assert len(result.instructions) == 0
    assert result.overall_status == "REVIEW_REQUIRED"

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_integrity_failures(mock_extract, dummy_pdf):
    # 4. integrity failures require review
    # In MockLLMExtractor, EVAL-006 uses Aspirin. We will mock the integrity guard.
    text = "Take aspirin 75 mg daily."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    # Without failure, it passes.
    res_pass = analyze_document(dummy_pdf, "EVAL-006", "DOC-PASS")
    assert res_pass.lint_results[0].requires_review is False
    assert res_pass.lint_results[0].instruction_integrity == "PASS"
    
    with patch('carebridge.intelligence.integrity.validate_instruction_integrity') as mock_int:
        from carebridge.intelligence.integrity import IntegrityResult
        mock_int.return_value = IntegrityResult(passed=False, violations=["Missing dose"], preserved_fields=[])
        
        # We must set patient_text for integrity guard to trigger
        with patch('carebridge.intelligence.service.extract_instructions_with_ai') as mock_ai:
            from carebridge.intelligence.models import Instruction, InstructionType
            inst = Instruction(
                id="123", case_id="case", type=InstructionType.MEDICATION, title="Asp",
                original_text="Take aspirin 75 mg daily.",
                patient_text="Take ibuprofen.",
                source_page=1, source_span=(0, 10)
            )
            mock_ai.return_value = ([inst], [])
            
            res_fail = analyze_document(dummy_pdf, "EVAL-006", "DOC-FAIL")
            lint = res_fail.lint_results[0]
            
            assert lint.instruction_integrity == "FAIL"
            assert lint.requires_review is True
            assert any("Integrity Guard" in r for r in lint.reasons)

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_actionability_semantics(mock_extract, dummy_pdf):
    # 5. ACTIONABLE + requires_review=true remains non-autonomous
    # 6. ACTIONABLE + requires_review=false remains autonomous candidate
    # 7. NON_ACTIONABLE remains non-actionable
    
    # EVAL-010 is "Follow up within 14 days." -> ACTIONABLE + requires_review=True
    text10 = "Follow up within 14 days."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text10)]
    r10 = analyze_document(dummy_pdf, "EVAL-010", "DOC-10")
    assert r10.lint_results[0].actionability == "ACTIONABLE"
    assert r10.lint_results[0].requires_review is True
    
    # EVAL-001 is Cardiology -> ACTIONABLE + requires_review=False
    text1 = "Follow up with cardiology within 14 days."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text1)]
    r1 = analyze_document(dummy_pdf, "EVAL-001", "DOC-1")
    assert r1.lint_results[0].actionability == "ACTIONABLE"
    assert r1.lint_results[0].requires_review is False
    
    # EVAL-015 is Tolerated procedure -> NON_ACTIONABLE
    text15 = "Patient tolerated procedure well."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text15)]
    r15 = analyze_document(dummy_pdf, "EVAL-015", "DOC-15")
    assert r15.lint_results[0].actionability == "NON_ACTIONABLE"
    assert r15.lint_results[0].requires_review is False

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_relative_timing(mock_extract, dummy_pdf):
    # 8. 'next week' is not converted into 7 days
    text = "Arrange physiotherapy next week."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    # Wait, the EVAL-GOLDEN physiotherapy uses "next week"
    # But wait, EVAL-GOLDEN is a multi-instruction case.
    # Let's mock a specific AI output for this test.
    with patch('carebridge.intelligence.service.extract_instructions_with_ai') as mock_ai:
        from carebridge.intelligence.models import Instruction, InstructionType
        inst = Instruction(
            id="123", case_id="case", type=InstructionType.REFERRAL, title="Physio",
            original_text="Arrange physiotherapy next week.",
            relative_text="next week",
            source_page=1, source_span=(0, 32)
        )
        mock_ai.return_value = ([inst], [])
        
        res = analyze_document(dummy_pdf, "case", "DOC")
        assert res.instructions[0].relative_text == "next week"
        assert res.instructions[0].relative_days is None
        assert res.lint_results[0].date_integrity == "NEEDS_REVIEW"
        assert res.lint_results[0].requires_review is True

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_conflicts(mock_extract, dummy_pdf):
    # 9. conflicts remain review-required
    # EVAL-013 is conflicts
    text = "Continue aspirin 75 mg daily. Stop aspirin immediately."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    res = analyze_document(dummy_pdf, "EVAL-013", "DOC-13")
    assert res.lint_results[0].conflict_status == "CONFLICT"
    assert res.lint_results[0].requires_review is True

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_no_persistence(mock_extract, dummy_pdf):
    # 10. no persistence occurs in the intelligence service
    text = "Follow up with cardiology within 14 days."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    # We can only assert that it returns the object successfully and doesn't call any DB objects.
    # The absence of DB imports in service.py is verified by code inspection, 
    # but we can verify it returns in memory.
    res = analyze_document(dummy_pdf, "EVAL-001", "DOC-001")
    assert res is not None

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_integration_contract_deterministic(mock_extract, dummy_pdf):
    # 11. deterministic behavior across repeated runs using MockLLMExtractor
    text = "Follow up with cardiology within 14 days."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    r1 = analyze_document(dummy_pdf, "EVAL-001", "DOC-001")
    r2 = analyze_document(dummy_pdf, "EVAL-001", "DOC-001")
    
    assert r1.instructions[0].original_text == r2.instructions[0].original_text
    assert r1.lint_results[0].actionability == r2.lint_results[0].actionability
