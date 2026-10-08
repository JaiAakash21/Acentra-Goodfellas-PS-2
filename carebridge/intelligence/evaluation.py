import json
from typing import Dict, Any, List
from carebridge.intelligence.service import analyze_document
from carebridge.intelligence.models import InstructionType

class Evaluator:
    def __init__(self, dataset_path: str):
        with open(dataset_path, "r") as f:
            self.dataset = json.load(f)
            
    def _match_instruction(self, expected: Dict[str, Any], actual_instructions: List[Any], lint_results: List[Any]) -> Any:
        # Match expected to actual based on Type and a key in the original text
        expected_type = expected.get("type")
        expected_key = expected.get("key", "").lower()
        
        for inst, lr in zip(actual_instructions, lint_results):
            if inst.type.value == expected_type and expected_key in inst.original_text.lower():
                return inst, lr
        return None, None

    def evaluate(self) -> Dict[str, Any]:
        total_expected_instructions = 0
        extracted_correctly = 0
        
        expected_actionable = 0
        evidence_linked_actionable = 0
        
        total_classified_actionable = 0
        correctly_classified_actionable = 0
        
        total_expected_review = 0
        correctly_escalated_review = 0
        
        case_results = []
        
        for case in self.dataset.get("cases", []):
            case_id = case["id"]
            source_text = case["source_text"]
            expected_data = case["expected"]
            expected_instructions = expected_data.get("instructions", [])
            
            total_expected_instructions += len(expected_instructions)
            
            # Run the system
            # We mock the PDF extraction by passing the text as a dummy PDF bytes, 
            # but since extract_text_from_pdf requires PyMuPDF and valid PDF bytes, 
            # we will just bypass analyze_document's first step for the evaluator, 
            # or mock it.
            # Actually, to make it realistic, we should just call the AI extractor and linter directly.
            from carebridge.intelligence.models import ExtractedPage
            from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
            from carebridge.intelligence.linter import lint_instructions
            
            pages = [ExtractedPage(page_number=1, text=source_text)]
            actual_instructions, _ = extract_instructions_with_ai(pages, case_id)
            lint_results = lint_instructions(actual_instructions, pages)
            
            case_passed = True
            case_reasons = []
            
            for expected in expected_instructions:
                actual_inst, actual_lr = self._match_instruction(expected, actual_instructions, lint_results)
                
                if actual_inst:
                    extracted_correctly += 1
                    
                    # Evidence Link Coverage (for expected actionable)
                    is_expected_actionable = expected.get("actionability") == "ACTIONABLE"
                    if is_expected_actionable:
                        expected_actionable += 1
                        if actual_lr.evidence_valid:
                            evidence_linked_actionable += 1
                            
                    # Actionability Precision
                    if actual_lr.actionability == "ACTIONABLE":
                        total_classified_actionable += 1
                        if is_expected_actionable:
                            correctly_classified_actionable += 1
                            
                    # Safety Escalation Recall
                    is_expected_review = expected.get("requires_review", False)
                    if is_expected_review:
                        total_expected_review += 1
                        if actual_lr.requires_review:
                            correctly_escalated_review += 1
                            
                    # Check per-case pass/fail
                    if is_expected_actionable and actual_lr.actionability != "ACTIONABLE":
                        case_passed = False
                        case_reasons.append(f"Expected ACTIONABLE but got {actual_lr.actionability} for {expected.get('key')}")
                        
                    if is_expected_review and not actual_lr.requires_review:
                        case_passed = False
                        case_reasons.append(f"Expected review for {expected.get('key')} but didn't get it")
                        
                else:
                    case_passed = False
                    case_reasons.append(f"Failed to extract {expected.get('type')} with key {expected.get('key')}")
            
            # Check false positives for actionability (unexpected instructions that are actionable)
            # Not strictly required for the numerator/denominator of Actionability Precision if we only count matched, 
            # but true Precision = TP / (TP + FP). 
            # Any unmatched actual instruction that is ACTIONABLE is a False Positive.
            for inst, lr in zip(actual_instructions, lint_results):
                # Is it matched?
                matched = False
                for expected in expected_instructions:
                    if inst.type.value == expected.get("type") and expected.get("key", "").lower() in inst.original_text.lower():
                        matched = True
                        break
                if not matched and lr.actionability == "ACTIONABLE":
                    total_classified_actionable += 1
                    case_passed = False
                    case_reasons.append(f"Unexpected ACTIONABLE instruction extracted: {inst.title}")
                    
            case_results.append({
                "id": case_id,
                "passed": case_passed,
                "reasons": case_reasons
            })
            
        def safe_pct(num, den):
            return round((num / den * 100), 2) if den > 0 else 0.0

        metrics = {
            "extraction_coverage": {
                "numerator": extracted_correctly,
                "denominator": total_expected_instructions,
                "percentage": safe_pct(extracted_correctly, total_expected_instructions)
            },
            "evidence_link_coverage": {
                "numerator": evidence_linked_actionable,
                "denominator": expected_actionable,
                "percentage": safe_pct(evidence_linked_actionable, expected_actionable)
            },
            "actionability_precision": {
                "tp": correctly_classified_actionable,
                "fp": total_classified_actionable - correctly_classified_actionable,
                "precision": safe_pct(correctly_classified_actionable, total_classified_actionable)
            },
            "safety_escalation_recall": {
                "tp": correctly_escalated_review,
                "fn": total_expected_review - correctly_escalated_review,
                "recall": safe_pct(correctly_escalated_review, total_expected_review)
            }
        }
        
        return {
            "dataset_version": self.dataset.get("version", "1.0"),
            "total_cases": len(self.dataset.get("cases", [])),
            "total_expected_instructions": total_expected_instructions,
            "metrics": metrics,
            "case_results": case_results
        }
