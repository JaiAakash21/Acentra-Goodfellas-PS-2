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

## 5. Metric A: Extraction Coverage
Measures the percentage of expected instructions that were successfully extracted by the pipeline.
`Extraction Coverage = correctly extracted expected instructions / total expected instructions`

## 6. Metric B: Evidence-link Coverage
Measures how many of the expected `ACTIONABLE` instructions have valid evidence anchors directly traceable to the PDF bounds without substring fuzzy-matching.
`Evidence-Link Coverage = valid evidence-linked actionable instructions / expected actionable instructions`

## 7. Metric C: Actionability Precision
Measures whether the system correctly identifies action-bearing instructions, independent of whether those instructions require review.
In CareBridge, `ACTIONABLE + requires_review=true` is a valid state for an instruction that contains an action but cannot proceed autonomously (e.g. missing provider, conflicting meds). This metric simply evaluates the presence of an action.
`Precision = True Actions / All Classified Actions`

## 8. Metric D: Autonomous Actionability Precision
Measures whether instructions identified as eligible for autonomous handling are actually eligible for autonomous handling.
An instruction is autonomous only when `actionability == "ACTIONABLE"` AND `requires_review == False`.
`Precision = True Autonomous Actions / All Classified Autonomous Actions`

## 9. Metric E: Safety Escalation Recall
Measures whether review-required cases are correctly escalated.
Missing a true positive here means a dangerous or ambiguous instruction bypassed the safety gate.
`Recall = Correctly escalated review cases / Total expected review cases`

## 10. Offline Execution
The entire evaluation framework can be executed locally offline without an OpenAI API key. The `MockLLMExtractor` recognizes `EVAL-` case IDs and generates the deterministic simulated structural output, allowing CI/CD pipelines to validate the Linter continuously.

## 11. How to Run
```bash
python scripts/run_evaluation.py
```

## Important Disclaimer
**The metrics reported by this evaluator are measured results from the current synthetic dataset and are not clinical validation.** They exist to prevent regressions and guide prototype development.
