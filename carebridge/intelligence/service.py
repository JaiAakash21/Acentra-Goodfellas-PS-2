from carebridge.intelligence.models import DocumentAnalysisResult, DocumentSummary
from carebridge.intelligence.extraction import extract_text_from_pdf
from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
from carebridge.intelligence.linter import lint_instructions

def analyze_document(document_bytes: bytes, case_id: str, document_id: str) -> DocumentAnalysisResult:
    """
    Main service entrypoint for Member 2 logic.
    1. Extracts PDF text and page info.
    2. Runs AI to extract structured instructions.
    3. Lints the instructions to evaluate evidence, completion, safety, etc.
    4. Returns a combined analysis result for Member 1/4 to process.
    """
    
    # 1. Extraction (PyMuPDF)
    extracted_pages = extract_text_from_pdf(document_bytes)
    
    # 2. AI Extraction
    instructions = extract_instructions_with_ai(extracted_pages, case_id)
    
    # 3. Linter
    lint_results = lint_instructions(instructions)
    
    # 4. Result Aggregation
    total_instructions = len(instructions)
    needs_review = sum(1 for res in lint_results if res.requires_review)
    actionable = sum(1 for res in lint_results if res.actionability == "ACTIONABLE" and not res.requires_review)
    
    overall_status = "REVIEW_REQUIRED" if needs_review > 0 else "VALID"
    if total_instructions == 0:
        overall_status = "VALID" # Nothing to review
        
    summary = DocumentSummary(
        total=total_instructions,
        actionable=actionable,
        needs_review=needs_review
    )
    
    return DocumentAnalysisResult(
        document_id=document_id,
        instructions=instructions,
        lint_results=lint_results,
        overall_status=overall_status,
        summary=summary
    )
