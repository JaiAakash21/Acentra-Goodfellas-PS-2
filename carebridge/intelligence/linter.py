from typing import List
from carebridge.intelligence.models import Instruction, LintResult, ExtractedPage, InstructionType

def normalize_for_pdf_matching(text: str) -> str:
    """Normalize PDF whitespace for deterministic evidence matching."""
    import re
    return re.sub(r'\s+', ' ', text).strip()

def lint_instructions(instructions: List[Instruction], pages: List[ExtractedPage]) -> List[LintResult]:
    results = []
    
    for i, inst in enumerate(instructions):
        reasons = []
        requires_review = False
        
        # 1. Schema / Base checks
        if not inst.type or inst.type == InstructionType.UNKNOWN:
            requires_review = True
            reasons.append("Instruction type is UNKNOWN or missing.")
            
        # 2. Evidence Check
        evidence_valid = False
        if inst.source_page is not None and inst.source_span is not None and inst.original_text:
            page_obj = next((p for p in pages if p.page_number == inst.source_page), None)
            if page_obj:
                start, end = inst.source_span
                if 0 <= start <= end <= len(page_obj.text):
                    extracted_span_text = page_obj.text[start:end]
                    if normalize_for_pdf_matching(inst.original_text) == normalize_for_pdf_matching(extracted_span_text):
                        evidence_valid = True
        
        if not evidence_valid:
            reasons.append("Evidence anchor could not be validated.")
            requires_review = True

        # 3. Date Integrity Check
        date_integrity = "VALID"
        orig_lower = (inst.original_text or "").lower()
        
        if inst.relative_text and not inst.relative_days and not inst.date:
            date_integrity = "NEEDS_REVIEW"
            reasons.append(f"Relative timing requires exact scheduling: {inst.relative_text}")
            requires_review = True
            
        ambiguous_timings = ["soon", "later", "when possible"]
        if any(w in orig_lower for w in ambiguous_timings):
            date_integrity = "INVALID"
            reasons.append("Ambiguous timing.")
            requires_review = True

        # 4. Completeness Check
        is_complete = True
        if not inst.title or not inst.original_text:
            is_complete = False
            reasons.append("Instruction is missing title or original text.")
            
        if inst.type == InstructionType.APPOINTMENT:
            # Vague appointments missing a target (like cardiology, pcp, dr, specific name)
            import re
            targets = ["with", "dr", "cardiology", "neurology", "pcp", "clinic", "specialist"]
            if "follow up" in orig_lower and not any(re.search(r'\b' + t + r'\b', orig_lower) for t in targets):
                is_complete = False
                reasons.append("Appointment missing specific target/provider.")
        elif inst.type == InstructionType.TEST:
            import re
            tests = ["cbc", "mri", "x-ray", "blood", "scan", "ultrasound", "ecg", "ekg"]
            if "test" in orig_lower and not any(re.search(r'\b' + t + r'\b', orig_lower) for t in tests):
                is_complete = False
                reasons.append("Test missing specific test name.")
        elif inst.type == InstructionType.MEDICATION:
            if "prescribed medication" in orig_lower or inst.title.lower() in ["medication", "continue medication"]:
                is_complete = False
                reasons.append("Medication missing identity/dose/frequency.")
                
        completeness = "COMPLETE" if is_complete else "INCOMPLETE"
        if not is_complete:
            requires_review = True

        # 5. Non-Actionability Check
        actionability = "ACTIONABLE"
        non_actionable_phrases = ["tolerated", "history of", "stable", "completed successfully", "patient has"]
        if any(p in orig_lower for p in non_actionable_phrases):
            actionability = "NON_ACTIONABLE"
            reasons.append("Statement is informational, not an action.")
            
        if not evidence_valid and actionability == "ACTIONABLE":
            actionability = "NEEDS_REVIEW"
            
        if inst.type == InstructionType.UNKNOWN and actionability != "NON_ACTIONABLE":
             actionability = "NEEDS_REVIEW"

        # 6. Duplicates & 7. Conflicts
        conflict_status = "NONE"
        duplicate_status = "NONE"
        
        for j, other in enumerate(instructions):
            if i == j:
                continue
            
            other_lower = (other.original_text or "").lower()
            
            # Duplicate check
            if inst.type == other.type and inst.title.lower() == other.title.lower():
                if inst.relative_days == other.relative_days and inst.date == other.date:
                    # Same type, title, and timing
                    duplicate_status = "DUPLICATE"
                    if "Duplicate instruction detected" not in reasons:
                        reasons.append("Duplicate instruction detected.")
                        # We don't strictly require review just for a duplicate, but we mark it.
                        
                elif inst.relative_days != other.relative_days:
                    # Conflict: Same title/type but different timing
                    conflict_status = "CONFLICT"
                    if "Conflicting timing detected." not in reasons:
                        reasons.append("Conflicting timing detected.")
                        requires_review = True

            # Conflict check for medications (Continue vs Stop)
            if inst.type == InstructionType.MEDICATION and other.type == InstructionType.MEDICATION:
                # If they share a common term (like aspirin) and one says stop and other continue
                common_terms = set(orig_lower.split()).intersection(set(other_lower.split()))
                if len(common_terms) >= 1: # Basic heuristic
                    if ("continue" in orig_lower and "stop" in other_lower) or ("stop" in orig_lower and "continue" in other_lower):
                        conflict_status = "CONFLICT"
                        if "Conflicting medication instruction (continue vs stop)." not in reasons:
                            reasons.append("Conflicting medication instruction (continue vs stop).")
                            requires_review = True

        # 8. Instruction Integrity (handled separately by integrity guard, but preserve field)
        instruction_integrity = "PASS"

        # 9. Clinical Sensitivity
        clinical_sensitivity = inst.clinical_sensitivity or "LOW"
        sensitive_keywords = ["continue previous regimen", "dizziness worsens", "warning", "if "]
        if any(kw in orig_lower for kw in sensitive_keywords) or inst.type == InstructionType.WARNING:
            clinical_sensitivity = "HIGH"
            reasons.append("Clinically sensitive instruction or warning.")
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
