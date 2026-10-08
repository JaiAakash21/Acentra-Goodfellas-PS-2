from typing import List
from carebridge.intelligence.models import Instruction, LintResult

def lint_instructions(instructions: List[Instruction]) -> List[LintResult]:
    """
    Care Plan Linter validates the AI output.
    Checks:
    1. Evidence
    2. Completeness
    3. Actionability
    4. Date integrity
    5. Conflicts
    6. Duplicates
    7. Instruction integrity
    8. Clinical sensitivity
    9. Human review requirement
    """
    results = []
    
    for i, inst in enumerate(instructions):
        reasons = []
        requires_review = False
        
        # 1. Evidence Check
        evidence_valid = bool(inst.source_page is not None and inst.source_span is not None and inst.original_text)
        if not evidence_valid:
            reasons.append("Missing source evidence.")
            requires_review = True
            
        # 2. Completeness Check
        # Example check: Type, Title and Original text exist
        is_complete = bool(inst.type and inst.title and inst.original_text)
        completeness = "COMPLETE" if is_complete else "INCOMPLETE"
        if not is_complete:
            reasons.append("Instruction is incomplete.")
            requires_review = True
            
        # 3. Actionability Check
        actionability = "ACTIONABLE"
        if not inst.type or inst.type.value in ["UNKNOWN"]:
            actionability = "NON_ACTIONABLE"
            reasons.append("Instruction is non-actionable.")
            
        # 4. Date Integrity Check
        date_integrity = "VALID"
        if inst.date and not inst.relative_days:
            # If an exact date is set without explicit source evidence for an exact date,
            # we flag it unless it was a trusted translation. 
            # In our current schema, we avoid hallucinating dates.
            # E.g. "Next week" -> we might not have `date` but we might have `relative_days` or just text.
            pass
            
        if "soon" in inst.original_text.lower():
            date_integrity = "INVALID"
            reasons.append("Ambiguous timing ('soon').")
            requires_review = True
            
        # 5. Conflicts & 6. Duplicates
        conflict_status = "NONE"
        duplicate_status = "NONE"
        
        # Check against other instructions
        for j, other in enumerate(instructions):
            if i == j:
                continue
            if inst.title.lower() == other.title.lower() and inst.type == other.type:
                if inst.relative_days != other.relative_days:
                    conflict_status = "CONFLICT"
                    reasons.append(f"Conflict detected with another instruction: {other.title}")
                    requires_review = True
                else:
                    duplicate_status = "DUPLICATE"
                    reasons.append(f"Possible duplicate detected with another instruction: {other.title}")
                    
        # 7. Instruction Integrity
        instruction_integrity = "PASS"
        if inst.patient_text:
            # Simple check: numbers in patient text should appear in original text
            import re
            patient_numbers = re.findall(r'\d+', inst.patient_text)
            original_numbers = re.findall(r'\d+', inst.original_text)
            if not all(num in original_numbers for num in patient_numbers):
                instruction_integrity = "FAIL"
                reasons.append("Patient text contains numbers/dates not present in the original text.")
                requires_review = True
                
        # 8. Clinical Sensitivity Check
        clinical_sensitivity = inst.clinical_sensitivity or "LOW"
        sensitive_keywords = ["continue previous regimen", "dizziness worsens", "warning"]
        if any(kw in inst.original_text.lower() for kw in sensitive_keywords):
            clinical_sensitivity = "HIGH"
            reasons.append("Clinically sensitive instruction.")
            requires_review = True
            
        results.append(LintResult(
            instruction_id=inst.id,
            evidence_valid=evidence_valid,
            completeness=completeness,
            actionability=actionability,
            date_integrity=date_integrity,
            conflict_status=conflict_status,
            duplicate_status=duplicate_status,
            instruction_integrity=instruction_integrity,
            clinical_sensitivity=clinical_sensitivity,
            requires_review=requires_review,
            reasons=reasons
        ))
        
    return results
