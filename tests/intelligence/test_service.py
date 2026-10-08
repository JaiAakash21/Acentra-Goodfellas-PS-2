import pytest
from unittest.mock import patch
from carebridge.intelligence.service import analyze_document
from carebridge.intelligence.models import ExtractedPage

@patch('carebridge.intelligence.service.extract_text_from_pdf')
def test_analyze_document_golden_demo(mock_extract):
    text = "Follow up with cardiology within 14 days. CBC in 5 days. Arrange physiotherapy next week. Continue prescribed medication. If dizziness worsens, contact your care team. Continue previous regimen."
    mock_extract.return_value = [ExtractedPage(page_number=1, text=text)]
    
    result = analyze_document(b"dummy_pdf_bytes", "CASE-001", "DOC-001")
    
    assert result.document_id == "DOC-001"
    assert len(result.instructions) == 6
    assert result.summary.total == 6
    
    # Check that overall status is REVIEW_REQUIRED because some instructions are sensitive
    assert result.overall_status == "REVIEW_REQUIRED"
    assert result.summary.needs_review > 0
    
    # Assert that all lint results are present
    assert len(result.lint_results) == 6
    
    # Let's verify specific lint outcomes
    for lint in result.lint_results:
        inst = next(i for i in result.instructions if i.id == lint.instruction_id)
        if inst.title == "Continue previous regimen":
            assert lint.requires_review is True
            assert lint.clinical_sensitivity == "HIGH"

def test_analyze_document_real_pdf():
    with open("data/synthetic/sample_discharge/golden_discharge.pdf", "rb") as f:
        pdf_bytes = f.read()
    
    result = analyze_document(pdf_bytes, "CASE-002", "DOC-002")
    
    assert result.document_id == "DOC-002"
    assert len(result.instructions) == 6
    assert result.summary.total == 6
    assert result.overall_status == "REVIEW_REQUIRED"
