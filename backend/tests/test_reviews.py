from tests.conftest import COORD, PATIENT, REVIEWER, task_by_title


def rid(client):
    return client.get("/reviews", headers=REVIEWER).json()["data"][0]["review_id"]


def test_review_item_carries_everything_the_reviewer_needs(client):
    r = client.get(f"/reviews/{rid(client)}", headers=REVIEWER).json()["data"]
    assert r["original_text"] == "Take pain medicine as needed."
    assert r["source"]["page"] == 1 and r["confidence"] < 0.75 and r["reason"] and r["ai_interpretation"]
    assert "MISSING_DOSAGE" in r["reason_codes"]


def test_approve_activates_task_and_audits(client, store):
    r = rid(client)
    res = client.post(f"/reviews/{r}/resolve", json={"action": "APPROVE", "reviewer_id": "USR-3001", "notes": "ok"}, headers=REVIEWER)
    assert res.status_code == 200 and res.json()["data"]["status"] == "APPROVED"
    t = task_by_title(store, "Pain Medicine")
    assert t["status"] == "ACTIVE" and t["safety_status"] == "HUMAN_APPROVED"
    assert client.get("/cases/CASE-1001", headers=COORD).json()["data"]["workflow_state"] == "ACTIVE"
    actions = [a["action"] for a in client.get("/audit/CASE-1001", headers=COORD).json()["data"]["events"]
               if a["entity_id"] in (t["task_id"], r)]
    assert "REVIEW_RESOLVED" in actions and "TASK_APPROVED" in actions and "TASK_ACTIVATED" in actions
    assert client.post(f"/reviews/{r}/resolve", json={"action": "REJECT"}, headers=REVIEWER).status_code == 409


def test_reject_is_terminal(client, store):
    client.post(f"/reviews/{rid(client)}/resolve", json={"action": "REJECT", "notes": "unclear"}, headers=REVIEWER)
    assert task_by_title(store, "Pain Medicine")["status"] == "REJECTED"
    assert client.get("/cases/CASE-1001", headers=COORD).json()["data"]["rejected_task_count"] == 1


def test_edit_cannot_invent_clinical_info(client, store):
    r = rid(client)
    bad = client.post(f"/reviews/{r}/resolve", json={"action": "EDIT", "edited_fields": {
        "patient_friendly_text": "Take pain medicine 500 mg every 6 hours."}}, headers=REVIEWER)
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "UNSUPPORTED_CLINICAL_INFO"
    assert task_by_title(store, "Pain Medicine")["status"] == "NEEDS_REVIEW"
    ok = client.post(f"/reviews/{r}/resolve", json={"action": "EDIT", "edited_fields": {
        "title": "Pain medicine (as directed)"}}, headers=REVIEWER)
    assert ok.status_code == 200 and task_by_title(store, "Pain medicine (as directed)")["status"] == "ACTIVE"


def test_escalate_then_approve(client, store):
    r = rid(client)
    assert client.post(f"/reviews/{r}/resolve", json={"action": "ESCALATE"}, headers=REVIEWER).json()["data"]["status"] == "ESCALATED"
    assert task_by_title(store, "Pain Medicine")["status"] == "ESCALATED"
    assert client.post(f"/reviews/{r}/resolve", json={"action": "ESCALATE"}, headers=REVIEWER).status_code == 409
    assert client.post(f"/reviews/{r}/resolve", json={"action": "APPROVE"}, headers=REVIEWER).status_code == 200
    assert task_by_title(store, "Pain Medicine")["status"] == "ACTIVE"


def test_integrity_failure_blocks_activation_and_falls_back_on_approval(client, store):
    from app.schemas.case import CaseCreate
    from app.services import case_service
    c = case_service.create_case(store, store.get("users/USR-2001"), CaseCreate(patient_id="USR-1001"))
    body = {"instructions": [{"type": "MEDICATION", "title": "Metformin", "original_text": "Take Metformin 500 mg twice daily for 5 days.",
                              "patient_friendly_text": "Take Metformin 500 mg once daily.", "source": {"text": "Take Metformin 500 mg twice daily for 5 days.", "page": 1},
                              "medication": {"name": "Metformin", "dose": "500 mg", "frequency": "twice daily", "duration": "5 days"}, "confidence": 0.98}]}
    client.post(f"/cases/{c['case_id']}/extract", json=body, headers=COORD)
    t = store.list("tasks", {"case_id": c["case_id"]})[0]
    assert t["status"] == "NEEDS_REVIEW" and t["integrity_status"] == "INTEGRITY_FAILED"
    rv = store.list("reviews", {"case_id": c["case_id"]})[0]["review_id"]
    client.post(f"/reviews/{rv}/resolve", json={"action": "APPROVE"}, headers=REVIEWER)
    t = store.get(f"tasks/{t['task_id']}")
    assert t["status"] == "ACTIVE" and t["patient_friendly_text"] == t["original_text"]
