import os
import json
from carebridge.intelligence.evaluation import Evaluator

def main():
    print("================================")
    print("CAREBRIDGE AI EVALUATION")
    print("================================\n")
    
    evaluator = Evaluator("eval_dataset.json")
    results = evaluator.evaluate()
    
    print(f"Dataset: eval_dataset.json")
    print(f"Version: {results['dataset_version']}")
    print(f"Cases: {results['total_cases']}")
    print(f"Expected Instructions: {results['total_expected_instructions']}\n")
    
    metrics = results["metrics"]
    
    ec = metrics["extraction_coverage"]
    print("Extraction Coverage:")
    pct = f"{ec['percentage']}%" if ec['percentage'] is not None else "null"
    print(f"{ec['numerator']} / {ec['denominator']} = {pct}\n")
    
    elc = metrics["evidence_link_coverage"]
    print("Evidence-Link Coverage:")
    pct = f"{elc['percentage']}%" if elc['percentage'] is not None else "null"
    print(f"{elc['numerator']} / {elc['denominator']} = {pct}\n")
    
    ap = metrics["actionability_precision"]
    print("Actionability Precision:")
    print(f"TP: {ap['tp']}")
    print(f"FP: {ap['fp']}")
    pct = f"{ap['precision']}%" if ap['precision'] is not None else "null"
    print(f"Precision: {pct}\n")
    
    aap = metrics["autonomous_precision"]
    print("Autonomous Actionability Precision:")
    print(f"TP: {aap['tp']}")
    print(f"FP: {aap['fp']}")
    if aap['precision'] is None:
        print("Precision: null")
        print("No autonomous predictions in this dataset.\n")
    else:
        print(f"Precision: {aap['precision']}%\n")
    
    ser = metrics["safety_escalation_recall"]
    print("Safety Escalation Recall:")
    print(f"TP: {ser['tp']}")
    print(f"FN: {ser['fn']}")
    pct = f"{ser['recall']}%" if ser['recall'] is not None else "null"
    print(f"Recall: {pct}\n")
    
    print("================================\n")
    
    print("PER-CASE RESULTS:")
    for case in results["case_results"]:
        status = "PASS" if case["passed"] else "FAIL"
        print(f"CASE ID: {case['id']}")
        print(f"STATUS: {status}")
        
        # Determine values to show
        # Since a case might have multiple expected instructions, we'll summarize them or show for the first one for simplicity,
        # but the prompt asks for "Expected actionability, Actual actionability, Expected requires_review, Actual requires_review".
        # Let's print them for all expected instructions in the case.
        for i, expected in enumerate(case["expected"]):
            expected_key = expected.get("key", f"inst_{i}")
            exp_actionability = expected.get("actionability")
            exp_review = expected.get("requires_review", False)
            
            # Find matching actual instruction
            act_actionability = "N/A"
            act_review = "N/A"
            for inst, lr in zip(case["actual_instructions"], case["lint_results"]):
                if inst.type.value == expected.get("type") and expected.get("key", "").lower() in inst.original_text.lower():
                    act_actionability = lr.actionability
                    act_review = lr.requires_review
                    break
                    
            print(f"  - Key: {expected_key}")
            print(f"    Expected actionability: {exp_actionability} | Actual: {act_actionability}")
            print(f"    Expected requires_review: {exp_review} | Actual: {act_review}")
            
        if not case["passed"]:
            for reason in case["reasons"]:
                print(f"  - Failure Reason: {reason}")
        print()

if __name__ == "__main__":
    main()
