from carebridge.intelligence.extraction import extract_text_from_pdf
from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
from carebridge.intelligence.linter import lint_instructions

# We know tests/test_extractor.py creates a golden pdf, but we can just use the mock extractor's behavior directly.
from carebridge.intelligence.models import ExtractedPage

text = "Follow up with cardiology within 14 days. CBC in 5 days. Arrange physiotherapy next week. Continue prescribed medication. If dizziness worsens, contact your care team. Continue previous regimen."
pages = [ExtractedPage(page_number=1, text=text, blocks=[])]

instructions, _ = extract_instructions_with_ai(pages, "CASE-001")
lint_results = lint_instructions(instructions, pages)

for inst, lr in zip(instructions, lint_results):
    print(f"\n{inst.title.upper()}")
    print(f"- completeness: {lr.completeness}")
    print(f"- evidence valid: {lr.evidence_valid}")
    print(f"- actionability: {lr.actionability}")
    print(f"- date integrity: {lr.date_integrity}")
    print(f"- clinical sensitivity: {lr.clinical_sensitivity}")
    print(f"- requires review: {lr.requires_review}")
    print(f"- reasons: {lr.reasons}")
