# Intelligence Evaluation Framework

## 1. Dataset Purpose
The CareBridge intelligence layer relies on a fixed, deterministic evaluation framework to objectively measure extraction capability and safety. It ensures that system improvements do not silently break existing clinical instructions and that we do not rely on hallucinated accuracy percentages.

## 2. Dataset Version
Current version: `1.0` (contained in `eval_dataset.json`).

## 3. Case Categories
The dataset covers 17 curated scenarios (~30 instructions):
- **Basic Extraction**: Covers Appointments, Tests, Referrals, Warning conditions, Medications, and raw Care Instructions.
- **Timing**: Tests explicit dates vs relative timings (e.g. "within 14 days", "tomorrow", "soon").
- **Completeness**: Evaluates if the system properly marks items missing a target or identity as INCOMPLETE or NEEDS_REVIEW.
- **Conflicts & Duplicates**: Ensures the linter catches contradictory actions or exact copies.
- **Non-Actionable Text**: Ensures informational statements do not spawn clinical tasks.
- **Golden Scenario**: A complete, multi-instruction discharge string combining tests, follow-ups, and sensitive conditions.

## 4. Matching Methodology
Evaluations are completely deterministic. The evaluator pairs an `expected` JSON block with the system's output `Instruction` based on the Enum `Type` and a stable substring `key` located in the `original_text`. No LLMs are used to grade the results.

## 5. Extraction Coverage
Measures the percentage of expected instructions that were successfully extracted by the pipeline.
`Extraction Coverage = correctly extracted expected instructions / total expected instructions`

## 6. Evidence-link Coverage
Measures how many of the expected `ACTIONABLE` instructions have valid evidence anchors directly traceable to the PDF bounds without substring fuzzy-matching.
`Evidence-Link Coverage = valid evidence-linked actionable instructions / expected actionable instructions`

## 7. Actionability Precision
Evaluates the system's ability to cleanly filter out non-actionable or incomplete instructions from the automated queue. A false positive indicates an instruction was sent autonomously when it should have been blocked for review.
`Precision = TP / (TP + FP)`

## 8. Safety Escalation Recall
Measures the system's ability to flag sensitive, vague, or conflicting instructions for human review. Missing a true positive here means a dangerous or ambiguous instruction bypassed the safety gate.
`Recall = TP / (TP + FN)`

## 9. Offline Execution
The entire evaluation framework can be executed locally offline without an OpenAI API key. The `MockLLMExtractor` recognizes `EVAL-` case IDs and generates the deterministic simulated structural output, allowing CI/CD pipelines to validate the Linter continuously.

## 10. How to Run
```bash
python scripts/run_evaluation.py
```

## Important Disclaimer
**The metrics reported by this evaluator are measured results from the current synthetic dataset and are not clinical validation.** They exist to prevent regressions and guide prototype development.
