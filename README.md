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
    ├── prompts.py        # Strict prompt contracts prohibiting LLM clinical invention
    ├── ai_extractor.py   # LLM abstraction for extracting structured instructions
    ├── integrity.py      # Instruction Integrity Guard for patient-facing rewrites
    ├── linter.py         # Deterministic validation rules (The Care Plan Linter)
    ├── evaluation.py     # Deterministic evaluation metric calculator
    └── service.py        # Main entrypoint: analyze_document()

scripts/
└── run_evaluation.py     # Executes the evaluation test suite against eval_dataset.json

docs/
└── intelligence/
    ├── evaluation.md     # Documentation for evaluation metrics
    └── integration.md    # Documentation for cross-member integration contract

tests/
└── intelligence/
    ├── test_extractor.py             # Tests for AI extraction and hallucination checks
    ├── test_linter.py                # Tests for evidence, conflicts, actionability, etc.
    ├── test_service.py               # End-to-end integration tests
    ├── test_evaluation.py            # Tests for the evaluation metrics module
    └── test_integration_contract.py  # Tests enforcing the downstream safety boundaries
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

### Actionability vs. Autonomous Candidate
It is critical that downstream members distinguish between genuine actionability and the safety to autonomously orchestrate. 
- **`ACTIONABLE`**: The instruction is a genuine follow-up action.
- **`ACTIONABLE` + `requires_review = True`**: The instruction is a real action, but lacks specific details, contains sensitive wording, or fails an integrity check. It **MUST NOT** be automatically orchestrated and must be sent to the Member 4 safety gateway.
- **`ACTIONABLE` + `requires_review = False`**: The instruction is an **Autonomous Candidate** and may proceed through standard orchestration.
- **`NON_ACTIONABLE`**: The instruction is purely informational.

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

3. Run the evaluation suite:
```bash
python -m scripts.run_evaluation
```
The evaluation suite measures deterministic performance over the `eval_dataset.json` synthetic dataset, reporting on Extraction Coverage, Evidence-Link Coverage, Actionability Precision, Autonomous Actionability Precision, and Safety Escalation Recall.
