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
    assert "safety_escalation_recall" in metrics
    
    for metric in ["extraction_coverage", "evidence_link_coverage"]:
        assert "numerator" in metrics[metric]
        assert "denominator" in metrics[metric]
        assert "percentage" in metrics[metric]

def test_evaluator_golden_scenario_exists():
    with open("eval_dataset.json", "r") as f:
        data = json.load(f)
    golden = next((c for c in data["cases"] if c["id"] == "EVAL-GOLDEN"), None)
    assert golden is not None
    assert golden["expected"]["instruction_count"] == 6

def test_evaluation_deterministic_and_offline():
    # Because we use MockLLMExtractor and a deterministic evaluator, 
    # running it twice should yield identical results.
    evaluator = Evaluator("eval_dataset.json")
    results1 = evaluator.evaluate()
    results2 = evaluator.evaluate()
    assert results1["metrics"] == results2["metrics"]
