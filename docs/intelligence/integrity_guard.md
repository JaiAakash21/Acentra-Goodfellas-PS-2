# Instruction Integrity Guard

## 1. What Instruction Integrity Means
Instruction Integrity represents the guarantee that a patient-friendly rewrite or AI generation preserves the exact clinical meaning of the original validated instruction. An instruction has high integrity when its meaning is identical despite formatting or phrasing changes.

## 2. Why Exact String Equality is Insufficient
If we demand exact string equality, the generation pipeline is practically useless because sentences like `"Take aspirin 75 mg once daily"` cannot be transformed into more readable forms like `"Take aspirin 75 mg every day"`. Semantic preservation allows for phrasing improvements while remaining safe.

## 3. Which Fields are Protected
The Guard explicitly extracts and protects:
- **Numbers**: Dosages, quantities, duration, timing amounts (e.g., `75`, `1`, `14`)
- **Negations**: Words like `not`, `no`, `stop`, `avoid`, `unless`
- **Conditionals**: Clauses starting with `if`, `when`, `unless`
- **Critical Terms**: Known medical entities (medication names like `aspirin`, departments like `cardiology`, conditions like `dizziness`, dates like `october`)

## 4. How Deterministic Checks Work
The system executes a deterministic parity check. It extracts the sets of protected tokens from both the `original_text` and `patient_text`. It accounts for trivial variations (e.g., mapping `"twice"` to `"2"`). If the sets differ (e.g., the patient text introduces a new medication name or alters a number), the guard throws an integrity violation.

## 5. What Happens on Failure
If a violation is detected:
1. The `Instruction` object's `patient_text` is NOT silently modified.
2. The integrity check returns `passed=False` alongside specific `violations` (e.g., `"Number mismatch: original {'75', '1'}, patient {'150', '1'}"`).
3. The `LintResult` is updated with `instruction_integrity = "FAIL"`, `requires_review = True`, and the violations are appended to `reasons`.

## 6. Why the Guard is not a Clinical Safety Gateway
The Guard is purely a semantic parity checker. It answers: *"Did the rewrite preserve the original text's meaning?"* It DOES NOT answer: *"Is 150 mg of Aspirin a safe medical dosage?"* If the original source document mistakenly said `150 mg`, the Guard will validate `150 mg` as the correct rewrite.

## 7. How Member 4's Final Safety Layer Remains Separate
Because the Guard only flags `NEEDS_REVIEW` and acts strictly on structural parity, Member 4's Clinical Safety Gateway remains the ultimate authority. Member 4 will parse the `DocumentAnalysisResult`, observe any `requires_review = True` flags, and enforce the final API logic to block, approve, or route the case to human physicians.
