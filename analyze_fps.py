import json
from carebridge.intelligence.models import ExtractedPage
from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
from carebridge.intelligence.linter import lint_instructions

with open("eval_dataset.json", "r") as f:
    dataset = json.load(f)

for case in dataset["cases"]:
    case_id = case["id"]
    source_text = case["source_text"]
    expected_instructions = case["expected"]["instructions"]
    
    pages = [ExtractedPage(page_number=1, text=source_text)]
    actual_instructions, _ = extract_instructions_with_ai(pages, case_id)
    lint_results = lint_instructions(actual_instructions, pages)
    
    for expected in expected_instructions:
        expected_type = expected.get("type")
        expected_key = expected.get("key", "").lower()
        
        # Match
        matched_inst = None
        matched_lr = None
        for inst, lr in zip(actual_instructions, lint_results):
            if inst.type.value == expected_type and expected_key in inst.original_text.lower():
                matched_inst = inst
                matched_lr = lr
                break
                
        if matched_inst:
            actual_actionability = matched_lr.actionability
            actual_requires_review = matched_lr.requires_review
            actual_reasons = matched_lr.reasons
            expected_actionability = expected.get("actionability")
            expected_requires_review = expected.get("requires_review", False)
            
            # Check if this is a false positive
            is_expected_actionable = (expected_actionability == "ACTIONABLE")
            if actual_actionability == "ACTIONABLE" and not is_expected_actionable:
                print(f"FP Case: {case_id}")
                print(f"Source text: {source_text}")
                print(f"Actual actionability: {actual_actionability}")
                print(f"Actual requires_review: {actual_requires_review}")
                print(f"Actual review reason: {actual_reasons}")
                print(f"Expected actionability: {expected_actionability}")
                print(f"Expected review requirement: {expected_requires_review}")
                print("---")
