# Member 2 Intelligence Integration Contract

This document defines the integration boundary for CareBridge Member 2's Intelligence Layer.

## Member 2 Responsibility
Member 2 is responsible for:
- PyMuPDF extraction of text, blocks, and character bounds.
- Structured LLM extraction and prompt engineering.
- Deterministic evidence linking (strict exact-match substring, normalizing whitespace).
- Care Plan Linting (completeness, actionability, conflicts, duplicates, clinical sensitivity).
- Instruction Integrity Guard (preventing patient-facing rewrites from modifying clinical details).
- Providing a deterministic offline evaluation framework for extraction and safety.

Member 2 **DOES NOT** perform:
- Task or timeline record creation.
- Firestore/PostgreSQL persistence.
- LangGraph orchestration.
- Final clinical authorization (Member 4).
- User interface generation (Member 3).
- Role-based access control.

## Input Contract
The intelligence layer exposes a single integration point conceptually via the `analyze_document` function in `carebridge.intelligence.service`.

```python
from carebridge.intelligence.service import analyze_document

result = analyze_document(
    document_bytes=pdf_bytes, 
    case_id="UNIQUE_CASE_ID", 
    document_id="DOC_ID"
)
```

- **`document_bytes`**: Raw PDF file bytes to be analyzed.
- **`case_id`**: A unique identifier for this analysis run.
- **`document_id`**: An identifier for the document being processed.

The input contract requires no frontend-specific UI objects or database ORM models.

## Output Contract
The output is a fully constructed `DocumentAnalysisResult`. This object provides Member 1 and 4 with the complete intelligence output without persisting anything to a database.

```python
class DocumentAnalysisResult(BaseModel):
    document_id: str
    instructions: List[Instruction]
    lint_results: List[LintResult]
    extraction_errors: List[str]
    overall_status: str
    summary: DocumentSummary
```

## Actionability Semantics
Member 1 must interpret actionability based on the following rules:

- **`ACTIONABLE`**: The source text contains a genuine action or follow-up recommendation (e.g. "Follow up with cardiology", "Continue aspirin").
- **`NON_ACTIONABLE`**: The source text is purely informational (e.g. "Patient tolerated procedure well"). These do not trigger task workflows.
- **`requires_review`**: This boolean determines whether an instruction can proceed autonomously.

**Important Boundary Distinction:**
`ACTIONABLE + requires_review=True` means the instruction is a real task, but it is clinically sensitive, ambiguous, or lacks critical info (e.g. "Follow up soon", "Continue previous regimen"). **Member 1 MUST NOT autonomously orchestrate these; they MUST be routed to Member 4 (Human/Safety Gate) for review.** 

## Evidence Behavior
Every instruction output by the system has an exact-match `original_text` and a `source_span` linking to the original PyMuPDF byte index. The Linter's `evidence_valid` flag confirms that the exact string (modulo whitespace) is present in the document.

## Extraction Error Behavior
If the LLM returns invalid, hallucinated, or unparseable JSON schemas, Member 2 will NOT fabricate an `UNKNOWN` instruction. Instead, an error string will be appended to the `extraction_errors` list on the `DocumentAnalysisResult`, and `overall_status` will escalate to `REVIEW_REQUIRED`.

## Integrity Behavior
The Instruction Integrity Guard intercepts patient-facing rewritten text. If the rewrite hallucinates a dose, removes a date, or contradicts the clinical original text, the integrity fails. The result will have `requires_review = True`, and the reason will be appended to `lint_results[i].reasons`.

## Relative Date Behavior
Relative dates (e.g. "next week") are preserved as `relative_text = "next week"`. Member 2 does not guess the exact date or convert it to "7 days". If exact scheduling requires concrete timing, the instruction is flagged for review.

## Example Call Flow
Below is a conceptual example of how Member 1 might consume the Intelligence Layer. Note that Member 2 only returns the analysis result; Member 1 owns the routing logic.

```python
from carebridge.intelligence.service import analyze_document

def process_upload(pdf_bytes: bytes, doc_id: str):
    # 1. Member 2 Intelligence Layer
    result = analyze_document(
        document_bytes=pdf_bytes,
        case_id="case_123",
        document_id=doc_id
    )
    
    # 2. Member 1 Orchestration / Member 4 Safety
    for inst, lint_res in zip(result.instructions, result.lint_results):
        if lint_res.requires_review:
            # Route to Member 4's Human-in-the-Loop review queue
            route_to_safety_review_queue(inst, lint_res.reasons)
        else:
            if lint_res.actionability == "ACTIONABLE":
                # Safe for autonomous task creation
                create_autonomous_task(inst)
            else:
                # Informational
                persist_as_timeline_event(inst)
```
