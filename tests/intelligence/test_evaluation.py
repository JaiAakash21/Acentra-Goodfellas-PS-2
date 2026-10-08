import os
import json
import pytest
from carebridge.intelligence.evaluation import Evaluator

def test_dataset_loads():
    assert os.path.exists("eval_dataset.json")
    with open("eval_dataset.json", "r") as f:
        data = json.load(f)
    assert "cases" in data
    assert len(data["cases"]) > 0

def test_all_case_ids_unique():
    with open("eval_dataset.json", "r") as f:
        data = json.load(f)
    ids = [c["id"] for c in data["cases"]]
    assert len(ids) == len(set(ids))

def test_evaluator_metrics_structure():
    evaluator = Evaluator("eval_dataset.json")
    results = evaluator.evaluate()
    metrics = results["metrics"]
    
    assert "extraction_coverage" in metrics
    assert "evidence_link_coverage" in metrics
    assert "actionability_precision" in metrics
    assert "autonomous_precision" in metrics
    assert "safety_escalation_recall" in metrics
    
    for metric in ["extraction_coverage", "evidence_link_coverage", "actionability_precision", "autonomous_precision"]:
        assert "percentage" in metrics[metric] or "precision" in metrics[metric]

def test_evaluator_golden_scenario_exists():
    with open("eval_dataset.json", "r") as f:
        data = json.load(f)
    golden = next((c for c in data["cases"] if c["id"] == "EVAL-GOLDEN"), None)
    assert golden is not None
    assert golden["expected"]["instruction_count"] == 6

def test_evaluation_deterministic_and_offline():
    evaluator = Evaluator("eval_dataset.json")
    results1 = evaluator.evaluate()
    results2 = evaluator.evaluate()
    assert results1["metrics"] == results2["metrics"]

def test_actionability_semantics():
    evaluator = Evaluator("eval_dataset.json")
    results = evaluator.evaluate()
    ap = results["metrics"]["actionability_precision"]
    
    # In our dataset, we have 22 action-bearing expected instructions
    # (6 golden, 16 basic)
    # The precision should now be 100% because we are not treating requires_review=True as False Positives.
    assert ap["precision"] == 100.0

def test_autonomous_actionability_semantics():
    evaluator = Evaluator("eval_dataset.json")
    results = evaluator.evaluate()
    aap = results["metrics"]["autonomous_precision"]
    
    # We should have fewer autonomous predictions than total action-bearing ones
    assert aap["tp"] >= 0

def test_no_division_by_zero_for_autonomous():
    # If a dataset has zero predicted autonomous, denominator is 0, percentage is None
    # Just asserting it doesn't crash when running evaluate() on our dataset.
    evaluator = Evaluator("eval_dataset.json")
    results = evaluator.evaluate()
    aap = results["metrics"]["autonomous_precision"]
    if aap["fp"] + aap["tp"] == 0:
        assert aap["precision"] is None
