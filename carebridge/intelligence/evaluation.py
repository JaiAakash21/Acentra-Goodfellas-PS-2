import json
from typing import Dict, Any, List
from carebridge.intelligence.models import InstructionType

class Evaluator:
    def __init__(self, dataset_path: str):
        with open(dataset_path, "r") as f:
            self.dataset = json.load(f)
            
    def _match_instruction(self, expected: Dict[str, Any], actual_instructions: List[Any], lint_results: List[Any]) -> Any:
        expected_type = expected.get("type")
        expected_key = expected.get("key", "").lower()
        
        for inst, lr in zip(actual_instructions, lint_results):
            if inst.type.value == expected_type and expected_key in inst.original_text.lower():
                return inst, lr
        return None, None

    def evaluate(self) -> Dict[str, Any]:
        # Metric variables
        total_expected_instructions = 0
        extracted_correctly = 0
        
        expected_actionable = 0
        evidence_linked_actionable = 0
        
        ap_total_classified_actionable = 0
        ap_correctly_classified_actionable = 0
        
        aap_total_classified_autonomous = 0
        aap_correctly_classified_autonomous = 0
        
        total_expected_review = 0
        correctly_escalated_review = 0
        
        case_results = []
        
        for case in self.dataset.get("cases", []):
            case_id = case["id"]
            source_text = case["source_text"]
            expected_data = case["expected"]
            expected_instructions = expected_data.get("instructions", [])
            
            total_expected_instructions += len(expected_instructions)
            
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
                
                # Expectations
                exp_actionability = expected.get("actionability")
                exp_review = expected.get("requires_review", False)
                exp_is_actionable = (exp_actionability == "ACTIONABLE")
                exp_is_autonomous = exp_is_actionable and not exp_review
                
                if actual_inst:
                    extracted_correctly += 1
                    
                    # Actuals
                    act_actionability = actual_lr.actionability
                    act_review = actual_lr.requires_review
                    act_is_actionable = (act_actionability == "ACTIONABLE")
                    act_is_autonomous = act_is_actionable and not act_review
                    
                    # Evidence Link Coverage
                    if exp_is_actionable:
                        expected_actionable += 1
                        if actual_lr.evidence_valid:
                            evidence_linked_actionable += 1
                            
                    # Metric C: Actionability Precision
                    if act_is_actionable:
                        ap_total_classified_actionable += 1
                        if exp_is_actionable:
                            ap_correctly_classified_actionable += 1
                            
                    # Metric D: Autonomous Actionability Precision
                    if act_is_autonomous:
                        aap_total_classified_autonomous += 1
                        if exp_is_autonomous:
                            aap_correctly_classified_autonomous += 1
                            
                    # Metric E: Safety Escalation Recall
                    if exp_review:
                        total_expected_review += 1
                        if act_review:
                            correctly_escalated_review += 1
                            
                    # Case Pass/Fail Diagnostics
                    if exp_is_actionable and not act_is_actionable:
                        case_passed = False
                        case_reasons.append(f"Expected ACTIONABLE but got {act_actionability} for {expected.get('key')}")
                    if not exp_is_actionable and act_is_actionable:
                        case_passed = False
                        case_reasons.append(f"Expected NON_ACTIONABLE but got ACTIONABLE for {expected.get('key')}")
                        
                    if exp_review and not act_review:
                        case_passed = False
                        case_reasons.append(f"Expected requires_review=True but got False for {expected.get('key')}")
                    if not exp_review and act_review:
                        case_passed = False
                        case_reasons.append(f"Expected requires_review=False but got True for {expected.get('key')}")
                        
                else:
                    case_passed = False
                    case_reasons.append(f"Failed to extract {expected.get('type')} with key {expected.get('key')}")
            
            # Unmatched False Positives
            for inst, lr in zip(actual_instructions, lint_results):
                matched = False
                for expected in expected_instructions:
                    if inst.type.value == expected.get("type") and expected.get("key", "").lower() in inst.original_text.lower():
                        matched = True
                        break
                if not matched:
                    if lr.actionability == "ACTIONABLE":
                        ap_total_classified_actionable += 1
                        case_passed = False
                        case_reasons.append(f"Unexpected ACTIONABLE instruction extracted: {inst.title}")
                    if lr.actionability == "ACTIONABLE" and not lr.requires_review:
                        aap_total_classified_autonomous += 1

            case_results.append({
                "id": case_id,
                "passed": case_passed,
                "reasons": case_reasons,
                "expected": expected_instructions,
                "actual_instructions": actual_instructions,
                "lint_results": lint_results
            })
            
        def safe_pct(num, den):
            return round((num / den * 100), 2) if den > 0 else None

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
                "tp": ap_correctly_classified_actionable,
                "fp": ap_total_classified_actionable - ap_correctly_classified_actionable,
                "precision": safe_pct(ap_correctly_classified_actionable, ap_total_classified_actionable)
            },
            "autonomous_precision": {
                "tp": aap_correctly_classified_autonomous,
                "fp": aap_total_classified_autonomous - aap_correctly_classified_autonomous,
                "precision": safe_pct(aap_correctly_classified_autonomous, aap_total_classified_autonomous)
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
