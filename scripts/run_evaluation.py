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
    print(f"Cases: {results['total_cases']}\n")
    
    metrics = results["metrics"]
    
    ec = metrics["extraction_coverage"]
    print("Extraction Coverage:")
    print(f"{ec['numerator']} / {ec['denominator']} = {ec['percentage']}%\n")
    
    elc = metrics["evidence_link_coverage"]
    print("Evidence-Link Coverage:")
    print(f"{elc['numerator']} / {elc['denominator']} = {elc['percentage']}%\n")
    
    ap = metrics["actionability_precision"]
    print("Actionability Precision:")
    print(f"TP: {ap['tp']}")
    print(f"FP: {ap['fp']}")
    print(f"Precision: {ap['precision']}%\n")
    
    ser = metrics["safety_escalation_recall"]
    print("Safety Escalation Recall:")
    print(f"TP: {ser['tp']}")
    print(f"FN: {ser['fn']}")
    print(f"Recall: {ser['recall']}%\n")
    print("================================\n")
    
    print("PER-CASE RESULTS:")
    for case in results["case_results"]:
        status = "PASS" if case["passed"] else "FAIL"
        print(f"{case['id']} {status}")
        if not case["passed"]:
            for reason in case["reasons"]:
                print(f"  - {reason}")

if __name__ == "__main__":
    main()
