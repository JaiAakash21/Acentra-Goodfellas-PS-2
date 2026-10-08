# CareBridge: Intelligence Layer (Member 2)

Welcome to the **CareBridge Document Intelligence** module. This layer handles the conversion of unstructured hospital discharge summaries into structured, validated, and evidentially linked follow-up instructions.

This repository currently implements **Layer 1 (Member 2)** of the CareBridge architecture.

## Responsibilities

This module is exclusively responsible for the early intelligence and validation section:
`PDF -> Extraction -> AI Interpretation -> Evidence Linking -> Care Plan Linter -> Structured Result`

It intentionally **avoids** crossing into the responsibilities of:
*   **Member 1:** Orchestration, Tasks, Firestore, LangGraph.
*   **Member 3:** Next.js, React Frontend, UI components.
*   **Member 4:** Clinical Safety Gateway, Authentication, Voice.

## Core Principles

1.  **AI recommends.** The LLM extracts potential instructions based on text.
2.  **Evidence validates.** Every AI-generated instruction must map back to a specific `source_page` and `source_span` from the original document. No hallucinated dates or medications are permitted.
3.  **Rules protect.** The `Care Plan Linter` evaluates evidence validity, completeness, actionability, date integrity, conflicts, and clinical sensitivity.
4.  **Humans control sensitive decisions.** Highly sensitive instructions or unverified AI outputs are explicitly flagged with `REVIEW_REQUIRED`.

## Project Structure

```text
carebridge/
└── intelligence/
    ├── __init__.py
    ├── models.py         # Pydantic models (Instruction, LintResult, DocumentAnalysisResult)
    ├── extraction.py     # PyMuPDF text extraction preserving page boundaries
    ├── ai_extractor.py   # LLM abstraction for extracting structured instructions
    ├── linter.py         # Deterministic validation rules (The Care Plan Linter)
    └── service.py        # Main entrypoint: analyze_document()

tests/
└── intelligence/
    ├── eval_dataset.json # Dataset for the Golden Demo
    ├── test_extractor.py # Tests for AI extraction and hallucination checks
    ├── test_linter.py    # Tests for evidence, conflicts, actionability, etc.
    └── test_service.py   # End-to-end integration tests
```

## Integration Contract

Other members of the team (specifically Member 1 and Member 4) can consume this module via the `analyze_document` function.

```python
from carebridge.intelligence.service import analyze_document

# Pass raw PDF bytes and tracking IDs
result = analyze_document(
    document_bytes=b"...", 
    case_id="CASE-123", 
    document_id="DOC-ABC"
)

# Access the structured instructions
for instruction in result.instructions:
    print(f"[{instruction.type}] {instruction.title} (Confidence: {instruction.confidence})")

# Evaluate safety and review requirements
if result.overall_status == "REVIEW_REQUIRED":
    print(f"Needs human review: {result.summary.needs_review} instructions.")
    for lint in result.lint_results:
        if lint.requires_review:
            print(f"Instruction {lint.instruction_id} requires review: {', '.join(lint.reasons)}")
```

## Setup & Testing

Requirements are managed in `requirements.txt`.

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the test suite:
```bash
pytest tests/
```

The test suite includes the Golden Demo validation, ensuring all architectural boundaries and deterministic rule checks are working as expected.
