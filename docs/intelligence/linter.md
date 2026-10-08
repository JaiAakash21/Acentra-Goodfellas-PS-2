# Care Plan Linter

The Care Plan Linter is a deterministic validation gateway. It evaluates structured candidates proposed by the AI and determines if they are complete, evidence-backed, internally consistent, and actionable.

**CRITICAL BOUNDARY:** The Linter does NOT decide if an instruction is medically appropriate. It only decides if it is structurally valid, safe to hand to the next workflow stage, or if it requires human review. Final clinical safety remains outside Member 2's responsibility (Member 4's Clinical Safety Gateway).

## Check Order
The validation executes in this exact order to prevent later checks from overwriting fundamental failures:
1. Schema / Base checks
2. Evidence validation
3. Date integrity
4. Completeness
5. Non-Actionability
6. Duplicate & Conflict detection
7. Instruction Integrity
8. Clinical Sensitivity

## 1. Evidence Validation
Enforces the Phase 4.1 strict evidence rule.
- `source_page` and `source_span` must exist.
- The extracted span from the PDF must EXACTLY match the `original_text` (after harmless whitespace normalization).
- Substring or semantic matches are strictly rejected.
- **Failure:** `evidence_valid = False`, `requires_review = True`, degrades actionability.

## 2. Date Integrity
Validates timing constructs:
- Explicit intervals (e.g., `"within 14 days"`) are valid.
- Vague relative timing (e.g., `"next week"`) preserves `relative_text` but flags `NEEDS_REVIEW` if downstream exact scheduling is required. The linter does NOT hallucinate `"next week" == 7 days`.
- Ambiguous timings (e.g., `"soon"`, `"when possible"`) immediately flag `INVALID` and `NEEDS_REVIEW`.

## 3. Completeness
Completeness rules ensure downstream workflows have the minimum required context without inventing facts:
- **APPOINTMENT:** Must have a recognizable target (e.g., `"cardiology"`, `"pcp"`). Vague `"Follow up"` without a target is `INCOMPLETE`.
- **TEST:** Must identify a specific test (e.g., `"CBC"`, `"MRI"`). Vague `"Get the test done"` is `INCOMPLETE`.
- **MEDICATION:** `"Continue prescribed medication"` lacks medication identity, dose, and frequency. It is marked `INCOMPLETE` but preserved; tasks cannot be autonomously created without review.

## 4. Actionability
Detects statements that are informational rather than instructions (e.g., `"Patient tolerated procedure well"`, `"History of hypertension"`).
- Uses deterministic heuristics to flag these as `NON_ACTIONABLE`.
- A statement is not actionable merely because it contains a verb.

## 5. Duplicate Detection
Detects identical structural instructions.
- Checks normalized type, title, and timing.
- If identical, `duplicate_status = "DUPLICATE"`.
- Duplicates are flagged but source evidence is NEVER silently deleted.

## 6. Conflict Detection
Detects contradictions between instructions.
- **Appointments:** Same target but different timing (e.g., `"in 5 days"` vs `"in 30 days"`).
- **Medications:** Shared medication name but opposing actions (`"continue"` vs `"stop"`).
- When detected, marks both instructions as `CONFLICT` and `requires_review = True`. It does not automatically resolve the conflict.

## 7. Sensitivity
Preserves clinical sensitivity. Instructions containing `"continue previous regimen"`, `"dizziness worsens"`, or warning conditions flip `clinical_sensitivity = "HIGH"` and mandate review. Final safety authorization is routed downstream.

## Failure Behavior
If any check (other than harmless duplicates) fails, the `LintResult` will flip `requires_review = True` and append specific string explanations to the `reasons` list. The instruction is never silently dropped; it is surfaced to the review queue.
