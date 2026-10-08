def test_create_and_get_case(client):
    """Test case creation and fetching."""
    case_payload = {
        "patient_id": "PT-SYNTH-1001",
        "synthetic_mrn": "MRN-987654",
        "primary_diagnosis": "Congestive Heart Failure exacerbation",
        "summary": "Patient admitted for acute decompensated heart failure, stabilized.",
        "assigned_coordinator_id": "coord-01",
        "discharge_date": "2026-10-10",
    }
    response = client.post("/api/v1/cases", json=case_payload)
    assert response.status_code == 201
    created_case = response.json()
    assert created_case["patient_id"] == "PT-SYNTH-1001"
    assert created_case["status"] == "pending"
    case_id = created_case["id"]

    # Fetch case
    get_res = client.get(f"/api/v1/cases/{case_id}")
    assert get_res.status_code == 200
    assert get_res.json()["synthetic_mrn"] == "MRN-987654"


def test_task_clinical_review_safeguard(client):
    """Test that clinical tasks default to requiring human review and pending_review status."""
    # First create a case
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-2002",
        "synthetic_mrn": "MRN-112233",
    })
    case_id = case_res.json()["id"]

    # Create clinical task
    task_payload = {
        "case_id": case_id,
        "title": "Cardiology Follow-up within 7 Days",
        "category": "appointment",
        "requires_human_review": True,
        "is_clinical": True,
        "assigned_role": "clinician",
    }
    task_res = client.post("/api/v1/tasks", json=task_payload)
    assert task_res.status_code == 201
    task_data = task_res.json()
    assert task_data["requires_human_review"] is True
    assert task_data["status"] == "pending_review"


def test_human_in_the_loop_review_flow(client):
    """Test human clinician review and decision approval."""
    # 1. Create case & task
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-3003",
        "synthetic_mrn": "MRN-445566",
    })
    case_id = case_res.json()["id"]

    task_res = client.post("/api/v1/tasks", json={
        "case_id": case_id,
        "title": "Adjust Beta-Blocker Dosage",
        "requires_human_review": True,
        "is_clinical": True,
    })
    task_id = task_res.json()["id"]

    # 2. Submit for review
    review_res = client.post("/api/v1/reviews", json={
        "case_id": case_id,
        "task_id": task_id,
        "reviewer_id": "dr_smith",
        "reviewer_role": "clinician",
        "clinical_rationale": "High risk post-discharge medication titration",
    })
    assert review_res.status_code == 201
    review_id = review_res.json()["id"]

    # 3. Clinician approves the action
    decision_res = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        headers={"x-user-role": "clinician", "x-user-id": "dr_smith"},
        json={
            "decision": "approved",
            "clinical_rationale": "Verified safe with renal panel and HR",
            "reviewer_notes": "Dosage plan confirmed",
        }
    )
    assert decision_res.status_code == 200
    assert decision_res.json()["status"] == "approved"

    # 4. Check task transitioned out of pending_review to in_progress
    updated_task = client.get(f"/api/v1/tasks/{task_id}").json()
    assert updated_task["status"] == "in_progress"


def test_provider_directory(client):
    """Test synthetic provider registration and query."""
    provider_payload = {
        "name": "Dr. Alice Morgan, MD",
        "specialty": "Cardiology",
        "organization": "City Health Cardiology Clinic",
        "phone": "555-0199",
        "zip_code": "22030",
        "accepting_new_patients": True,
        "in_network": True,
        "rating": 4.9,
    }
    create_res = client.post("/api/v1/providers", json=provider_payload)
    assert create_res.status_code == 201
    provider_id = create_res.json()["id"]

    search_res = client.get("/api/v1/providers?specialty=Cardio")
    assert search_res.status_code == 200
    providers = search_res.json()
    assert any(p["id"] == provider_id for p in providers)


def test_execution_summary(client):
    """Test execution summary aggregation."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-4004",
        "synthetic_mrn": "MRN-778899",
    })
    case_id = case_res.json()["id"]

    summary_res = client.get(f"/api/v1/execution-summary/{case_id}")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["case_id"] == case_id
    assert summary["patient_id"] == "PT-SYNTH-4004"
    assert "total_tasks" in summary
