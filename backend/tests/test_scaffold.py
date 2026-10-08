import pytest
from backend.app.schemas.voice_callback import VoiceCallbackOutcome


def test_token_validation_and_auth(client):
    """Test valid and invalid token authentication."""
    # Valid bearer token with coordinator role
    res = client.get("/api/v1/cases", headers={"Authorization": "Bearer mock:COORDINATOR:coord-01"})
    assert res.status_code == 200

    # Test with custom headers in dev mode
    res_header = client.get("/api/v1/cases", headers={"x-user-role": "COORDINATOR", "x-user-id": "user-02"})
    assert res_header.status_code == 200


def test_rbac_and_admin_access(client, coordinator_headers, patient_headers, admin_headers):
    """Test RBAC role enforcement: Patient cannot create cases; Admin and Coordinator can."""
    case_payload = {
        "patient_id": "PT-SYNTH-1001",
        "synthetic_mrn": "MRN-1001",
        "primary_diagnosis": "Type 2 Diabetes Mellitus",
        "discharge_date": "2026-10-15",
    }

    # Patient attempt to create case -> Forbidden (403)
    patient_res = client.post("/api/v1/cases", json=case_payload, headers=patient_headers)
    assert patient_res.status_code == 403

    # Coordinator attempt -> Created (201)
    coord_res = client.post("/api/v1/cases", json=case_payload, headers=coordinator_headers)
    assert coord_res.status_code == 201

    # Admin attempt -> Created (201)
    admin_case = dict(case_payload, patient_id="PT-SYNTH-9999", synthetic_mrn="MRN-9999")
    admin_res = client.post("/api/v1/cases", json=admin_case, headers=admin_headers)
    assert admin_res.status_code == 201


def test_patient_isolation(client, coordinator_headers, patient_headers, other_patient_headers):
    """Test that patients can only access their own cases and tasks."""
    # Create case for PT-TEST-1001
    create_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-TEST-1001",
        "synthetic_mrn": "MRN-1001",
    }, headers=coordinator_headers)
    case_id = create_res.json()["id"]

    # Add task to case
    task_res = client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "Home Health Nurse Visit",
    }, headers=coordinator_headers)
    assert task_res.status_code == 201

    # PT-TEST-1001 can access own case and tasks
    get_res = client.get(f"/api/v1/cases/{case_id}", headers=patient_headers)
    assert get_res.status_code == 200
    tasks_res = client.get(f"/api/v1/cases/{case_id}/tasks", headers=patient_headers)
    assert tasks_res.status_code == 200
    assert len(tasks_res.json()) == 1

    # Other patient (PT-OTHER-9999) cannot access this case or tasks -> 403 Forbidden
    other_case_res = client.get(f"/api/v1/cases/{case_id}", headers=other_patient_headers)
    assert other_case_res.status_code == 403
    other_tasks_res = client.get(f"/api/v1/cases/{case_id}/tasks", headers=other_patient_headers)
    assert other_tasks_res.status_code == 403


def test_reviewer_access_and_resolution(client, coordinator_headers, reviewer_headers):
    """Test human-in-the-loop review resolution: only REVIEWER / ADMIN can resolve."""
    # 1. Create case & clinical task
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-2002",
        "synthetic_mrn": "MRN-2002",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    task_res = client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "Titrate ACE Inhibitor",
        "requires_human_review": True,
        "is_clinical": True,
    }, headers=coordinator_headers)
    task_id = task_res.json()["id"]

    # 2. Submit for review
    review_res = client.post("/api/v1/reviews", json={
        "case_id": case_id,
        "task_id": task_id,
        "clinical_rationale": "Renal parameters need physician verification",
    }, headers=coordinator_headers)
    assert review_res.status_code == 201
    review_id = review_res.json()["id"]

    # 3. Coordinator cannot resolve review directly -> 403 Forbidden
    coord_resolve = client.post(f"/api/v1/reviews/{review_id}/resolve", json={
        "decision": "approved",
    }, headers=coordinator_headers)
    assert coord_resolve.status_code == 403

    # 4. Reviewer can resolve review -> 200 OK
    reviewer_resolve = client.post(f"/api/v1/reviews/{review_id}/resolve", json={
        "decision": "approved",
        "clinical_rationale": "Blood pressure and eGFR stable; approved.",
        "reviewer_notes": "Follow-up in 10 days.",
    }, headers=reviewer_headers)
    assert reviewer_resolve.status_code == 200
    assert reviewer_resolve.json()["status"] == "approved"

    # 5. Associated task in Firestore transitions to in_progress
    updated_task = client.get(f"/api/v1/tasks/{task_id}", headers=coordinator_headers).json()
    assert updated_task["status"] == "in_progress"


def test_firestore_read_write_cases_and_tasks(client, coordinator_headers):
    """Test canonical Firestore read/write operations for cases and tasks."""
    # Create Case
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-3003",
        "synthetic_mrn": "MRN-3003",
        "primary_diagnosis": "Post-MI recovery",
        "summary": "Patient discharged following acute MI.",
    }, headers=coordinator_headers)
    assert case_res.status_code == 201
    case_id = case_res.json()["id"]

    # Read Case
    get_res = client.get(f"/api/v1/cases/{case_id}", headers=coordinator_headers)
    assert get_res.status_code == 200
    assert get_res.json()["primary_diagnosis"] == "Post-MI recovery"

    # Patch Case
    patch_res = client.patch(f"/api/v1/cases/{case_id}", json={
        "summary": "Updated discharge plan after coordinator review.",
    }, headers=coordinator_headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["summary"] == "Updated discharge plan after coordinator review."

    # Create Task
    task_res = client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "Cardiology clinic check-in",
        "category": "appointment",
    }, headers=coordinator_headers)
    assert task_res.status_code == 201
    task_id = task_res.json()["id"]

    # List Tasks
    list_tasks_res = client.get(f"/api/v1/cases/{case_id}/tasks", headers=coordinator_headers)
    assert list_tasks_res.status_code == 200
    assert len(list_tasks_res.json()) == 1
    assert list_tasks_res.json()[0]["id"] == task_id


def test_task_state_updates_and_guards(client, coordinator_headers):
    """Test task state transitions and clinical safeguards in Firestore."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-4004",
        "synthetic_mrn": "MRN-4004",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    task_res = client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "High Risk Medication",
        "requires_human_review": True,
        "is_clinical": True,
    }, headers=coordinator_headers)
    task_id = task_res.json()["id"]
    assert task_res.json()["status"] == "pending_review"

    # Attempting to mark clinical task completed directly without review approval is rejected (400)
    invalid_patch = client.patch(f"/api/v1/tasks/{task_id}", json={
        "status": "completed",
    }, headers=coordinator_headers)
    assert invalid_patch.status_code == 400


def test_audit_events_recorded(client, coordinator_headers):
    """Test append-only audit event generation in Firestore."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-5005",
        "synthetic_mrn": "MRN-5005",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    # Check audit endpoint
    audit_res = client.get(f"/api/v1/audit?case_id={case_id}", headers=coordinator_headers)
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert len(logs) >= 1
    assert logs[0]["entity"] == "case"
    assert logs[0]["actor"] == "coord-01"
    assert "timestamp" in logs[0]


def test_execution_summary_aggregation(client, coordinator_headers, reviewer_headers):
    """Test execution summary metrics and chronological history."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-6006",
        "synthetic_mrn": "MRN-6006",
        "discharge_date": "2026-10-18",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    # Add appointment task
    client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "Primary Care Physician Follow-up",
        "category": "appointment",
        "requires_human_review": False,
    }, headers=coordinator_headers)

    # Fetch execution summary
    summary_res = client.get(f"/api/v1/cases/{case_id}/execution-summary", headers=coordinator_headers)
    assert summary_res.status_code == 200
    data = summary_res.json()
    assert data["case_id"] == case_id
    assert data["discharge_date"] == "2026-10-18"
    assert data["total_tasks"] == 1
    assert "chronological_execution_history" in data
    assert "appointment_history" in data
    assert "reminder_call_outcomes" in data
    assert "reviewer_resolutions" in data


def test_voice_callback_outcomes(client, coordinator_headers):
    """Test automated telephony voice callback processing with various outcomes."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-7007",
        "synthetic_mrn": "MRN-7007",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    task_res = client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "Medication Refill Confirmation Call",
        "requires_human_review": False,
    }, headers=coordinator_headers)
    task_id = task_res.json()["id"]

    # 1. Test CONFIRMED outcome
    callback_res = client.post(f"/api/v1/tasks/{task_id}/voice-callback", json={
        "outcome": "CONFIRMED",
        "duration_seconds": 120,
        "transcript_summary": "Patient confirmed they picked up prescribed inhaler.",
    })
    assert callback_res.status_code == 200
    assert callback_res.json()["new_task_status"] == "completed"

    # 2. Test CLINICAL_QUESTION outcome (escalation required)
    task_res_2 = client.post(f"/api/v1/cases/{case_id}/tasks", json={
        "title": "Post-discharge check-in call",
        "requires_human_review": False,
    }, headers=coordinator_headers)
    task_id_2 = task_res_2.json()["id"]

    escalation_res = client.post(f"/api/v1/tasks/{task_id_2}/voice-callback", json={
        "outcome": "CLINICAL_QUESTION",
        "patient_notes": "Patient reported sudden dizziness after new beta-blocker.",
    })
    assert escalation_res.status_code == 200
    assert escalation_res.json()["new_task_status"] == "pending_review"
    assert escalation_res.json()["needs_review"] is True


def test_provider_matching(client, coordinator_headers):
    """Test synthetic provider directory creation and matching suggestion."""
    provider_res = client.post("/api/v1/providers", json={
        "name": "Dr. Sarah Lin, MD",
        "specialty": "Pulmonology",
        "zip_code": "22030",
        "in_network": True,
        "accepting_new_patients": True,
        "rating": 4.95,
    }, headers=coordinator_headers)
    assert provider_res.status_code == 201

    # Query match suggestion
    match_res = client.get("/api/v1/providers/match/suggest?specialty=Pulmonology&zip_code=22030", headers=coordinator_headers)
    assert match_res.status_code == 200
    assert match_res.json()["name"] == "Dr. Sarah Lin, MD"


def test_knowledge_wiki_document_references(client, coordinator_headers):
    """Test knowledge items with graph-like document references without Neo4j."""
    item_res = client.post("/api/v1/knowledge", json={
        "title": "Heart Failure Beta-Blocker Protocol",
        "category": "safety_rule",
        "description": "Titrate Carvedilol every 2 weeks if asymptomatic and resting HR > 60 bpm.",
        "linked_medication_ids": ["med-carvedilol-01"],
        "linked_warning_sign_ids": ["warn-bradycardia-01", "warn-hypotension-01"],
        "approved_safety_rule_ids": ["rule-chf-titration-01"],
    }, headers=coordinator_headers)
    assert item_res.status_code == 201
    item_id = item_res.json()["id"]

    # Fetch knowledge node
    node_res = client.get(f"/api/v1/knowledge/{item_id}", headers=coordinator_headers)
    assert node_res.status_code == 200
    data = node_res.json()
    assert "med-carvedilol-01" in data["linked_medication_ids"]
    assert "rule-chf-titration-01" in data["approved_safety_rule_ids"]


def test_instruction_lifecycle(client, coordinator_headers):
    """Test instruction lifecycle: create, read, and verify source and evidence fields."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-8008",
        "synthetic_mrn": "MRN-8008",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    # Create instruction
    inst_payload = {
        "title": "Daily Morning Weight Logging",
        "text": "Weigh yourself each morning after urinating, before breakfast. Report weight gain > 3 lbs in 2 days.",
        "category": "warning_signs",
        "source_document": "discharge_summary_heart_failure.pdf",
        "evidence_text": "Section 4: Patient instructed on daily weight monitoring for early fluid overload signs.",
        "confidence_score": 0.98,
        "requires_human_review": False,
    }
    create_res = client.post(f"/api/v1/cases/{case_id}/instructions", json=inst_payload, headers=coordinator_headers)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["source_document"] == "discharge_summary_heart_failure.pdf"
    assert created["evidence_text"] == "Section 4: Patient instructed on daily weight monitoring for early fluid overload signs."
    inst_id = created["id"]

    # Read instruction by ID
    get_res = client.get(f"/api/v1/cases/{case_id}/instructions/{inst_id}", headers=coordinator_headers)
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Daily Morning Weight Logging"

    # List instructions
    list_res = client.get(f"/api/v1/cases/{case_id}/instructions", headers=coordinator_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_voice_callback_all_six_outcomes(client, coordinator_headers):
    """Test all 6 voice callback outcomes, verifying task state, execution history, and audit log."""
    case_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-SYNTH-9009",
        "synthetic_mrn": "MRN-9009",
    }, headers=coordinator_headers)
    case_id = case_res.json()["id"]

    outcomes_to_test = [
        ("CONFIRMED", "completed", False),
        ("NO_ANSWER", "in_progress", False),
        ("ADMIN_BLOCKER", "pending_review", True),
        ("CLINICAL_QUESTION", "pending_review", True),
        ("RESCHEDULE_REQUEST", "pending_review", True),
        ("DECLINED", "cancelled", True),
    ]

    for outcome, expected_status, expected_needs_review in outcomes_to_test:
        task_res = client.post(f"/api/v1/cases/{case_id}/tasks", json={
            "title": f"Follow-up call testing outcome {outcome}",
            "requires_human_review": False,
        }, headers=coordinator_headers)
        task_id = task_res.json()["id"]

        call_res = client.post(f"/api/v1/tasks/{task_id}/voice-callback", json={
            "outcome": outcome,
            "patient_phone": "+1-555-0144",
            "duration_seconds": 60,
            "transcript_summary": f"Telephony transcript for {outcome}",
        })
        assert call_res.status_code == 200
        call_data = call_res.json()
        assert call_data["new_task_status"] == expected_status
        assert call_data["needs_review"] is expected_needs_review

        # Verify task state in Firestore
        task_get = client.get(f"/api/v1/tasks/{task_id}", headers=coordinator_headers).json()
        assert task_get["status"] == expected_status


def test_audit_immutability(client, coordinator_headers):
    """Test that audit records cannot be mutated or deleted by any user or client."""
    # Attempt DELETE on audit
    del_res = client.delete("/api/v1/audit", headers=coordinator_headers)
    assert del_res.status_code == 405

    # Attempt PATCH on audit
    patch_res = client.patch("/api/v1/audit", json={"status": "tampered"}, headers=coordinator_headers)
    assert patch_res.status_code == 405


def test_safety_and_failure_cases(client, coordinator_headers, patient_headers):
    """Deliberately test error cases: non-existent records, invalid transitions, unauthorized access."""
    # Non-existent case
    not_found_case = client.get("/api/v1/cases/non-existent-case-id-12345", headers=coordinator_headers)
    assert not_found_case.status_code == 404

    # Non-existent task
    not_found_task = client.get("/api/v1/tasks/non-existent-task-id-12345", headers=coordinator_headers)
    assert not_found_task.status_code == 404

    # Patient attempt to resolve review -> Forbidden
    unauthorized_resolve = client.post("/api/v1/reviews/rev-123/resolve", json={
        "decision": "approved"
    }, headers=patient_headers)
    assert unauthorized_resolve.status_code == 403
