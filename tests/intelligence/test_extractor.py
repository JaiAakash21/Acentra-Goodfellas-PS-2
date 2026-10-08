import pytest
from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
from carebridge.intelligence.models import ExtractedPage
from carebridge.intelligence.extraction import extract_text_from_pdf
import fitz

def test_golden_demo_extraction():
    text = "Follow up with cardiology within 14 days. CBC in 5 days. Arrange physiotherapy next week. Continue prescribed medication. If dizziness worsens, contact your care team. Continue previous regimen."
    pages = [ExtractedPage(page_number=1, text=text)]
    
    instructions, _ = extract_instructions_with_ai(pages, "CASE-001")
    
    assert len(instructions) == 6
    
    titles = [i.title for i in instructions]
    assert "Cardiology follow-up" in titles
    assert "CBC" in titles
    assert "Physiotherapy" in titles
    assert "Continue prescribed medication" in titles
    assert "Dizziness Warning" in titles
    assert "Continue previous regimen" in titles
    
    # Assert no hallucinated dates or meds (check that properties match expectations)
    cardio = next(i for i in instructions if i.title == "Cardiology follow-up")
    assert cardio.relative_days == 14
    assert cardio.date is None
    
    physio = next(i for i in instructions if i.title == "Physiotherapy")
    assert physio.relative_text == "next week"
    assert physio.relative_days is None
    
def test_conflict_extraction():
    text = "Follow up in 5 days. Follow up in 30 days."
    pages = [ExtractedPage(page_number=1, text=text)]
    instructions, _ = extract_instructions_with_ai(pages, "CASE-002")
    # Our mock extractor should extract both
    assert len(instructions) >= 2
    days = [i.relative_days for i in instructions if i.relative_days is not None]
    assert 5 in days
    assert 30 in days

def test_no_hallucinations():
    text = "test_dummy without any specific dates or meds"
    pages = [ExtractedPage(page_number=1, text=text)]
    instructions, _ = extract_instructions_with_ai(pages, "CASE-003")
    
    assert len(instructions) == 1
    assert instructions[0].date is None
    assert instructions[0].relative_days is None

def test_pdf_extraction_multi_page():
    doc = fitz.open()
    
    page1 = doc.new_page()
    page1.insert_text((50, 50), "Page 1 block 1.")
    page1.insert_text((50, 100), "Page 1 block 2.")
    
    page2 = doc.new_page()
    page2.insert_text((50, 50), "Page 2 block 1.")
    
    pdf_bytes = doc.write()
    doc.close()
    
    pages = extract_text_from_pdf(pdf_bytes)
    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert pages[1].page_number == 2
    
    # Check blocks
    assert len(pages[0].blocks) > 0
    assert len(pages[1].blocks) > 0
    
    assert "Page 1 block 1" in pages[0].text
    assert "Page 2 block 1" in pages[1].text
