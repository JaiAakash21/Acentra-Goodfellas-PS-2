from tests.conftest import ADMIN, COORD, OTHER, PATIENT, REVIEWER, task_by_title


def test_golden_pipeline_shape(client, store):
    tasks = client.get("/tasks?case_id=CASE-1001", headers=COORD).json()["data"]["tasks"]
    st = {t["title"]: t["status"] for t in tasks}
    assert st["Cardiology follow-up"] == "ACTIVE" and st["CBC test"] == "ACTIVE"
    assert st["Pain Medicine"] == "NEEDS_REVIEW"
    assert all(t["evidence"]["source_text"] and t["evidence"]["page"] for t in tasks)  # evidence-bound
    case = client.get("/cases/CASE-1001", headers=COORD).json()["data"]
    assert case["workflow_state"] == "NEEDS_REVIEW" and case["review_task_count"] == 1 and case["task_count"] == 6


def test_patient_never_sees_unreviewed_task(client, store):
    titles = [t["title"] for t in client.get("/tasks?case_id=CASE-1001", headers=PATIENT).json()["data"]["tasks"]]
    assert "Pain Medicine" not in titles and len(titles) == 5
    held = task_by_title(store, "Pain Medicine")["task_id"]
    assert client.get(f"/tasks/{held}", headers=PATIENT).status_code == 404
    ins = client.get("/cases/CASE-1001/instructions", headers=PATIENT).json()["data"]["instructions"]
    assert len(ins) == 5 and "confidence" not in ins[0]


def test_patient_completion_syncs_to_shared_state(client, store):
    tid = task_by_title(store, "CBC test")["task_id"]
    r = client.patch(f"/tasks/{tid}", json={"status": "COMPLETED"}, headers=PATIENT)
    assert r.status_code == 200 and r.json()["data"]["status"] == "COMPLETED"
    assert client.get(f"/tasks/{tid}", headers=COORD).json()["data"]["status"] == "COMPLETED"  # same doc
    assert client.get("/cases/CASE-1001", headers=COORD).json()["data"]["completed_task_count"] == 1
    summary = client.get("/cases/CASE-1001/execution-summary", headers=COORD).json()["data"]
    assert summary["summary"]["completed"] == 1


def test_completed_task_cannot_be_reactivated_or_recompleted(client, store):
    tid = task_by_title(store, "CBC test")["task_id"]
    client.patch(f"/tasks/{tid}", json={"status": "COMPLETED"}, headers=PATIENT)
    r = client.patch(f"/tasks/{tid}", json={"status": "COMPLETED"}, headers=PATIENT)
    assert r.status_code == 409 and r.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    assert client.patch(f"/tasks/{tid}", json={"status": "ACTIVE"}, headers=ADMIN).status_code == 409


def test_arbitrary_status_updates_rejected(client, store):
    tid = task_by_title(store, "CBC test")["task_id"]
    assert client.patch(f"/tasks/{tid}", json={"status": "APPROVED"}, headers=COORD).status_code == 409
    assert client.patch(f"/tasks/{tid}", json={"safety_status": "SAFE"}, headers=PATIENT).status_code == 422
    assert client.patch(f"/tasks/{tid}", json={"priority": "HIGH"}, headers=PATIENT).status_code == 403


def test_translation_must_preserve_numbers(client, store):
    tid = task_by_title(store, "Cardiology follow-up")["task_id"]
    bad = client.patch(f"/tasks/{tid}", json={"translated_text": "Visit cardiology within 7 days."}, headers=COORD)
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "INTEGRITY_FAILED"
    good = client.patch(f"/tasks/{tid}", json={"translated_text": "14 நாட்களுக்குள் இதய நோய் மருத்துவரை சந்திக்கவும்."}, headers=COORD)
    assert good.status_code == 200


def test_extraction_cannot_run_twice_and_external_candidates_are_validated(client, store):
    assert client.post("/cases/CASE-1001/extract", json={}, headers=COORD).status_code == 409
    bad = client.post("/cases/CASE-1001/extract", json={"instructions": [{"type": "TEST", "title": "x",
                      "original_text": "y", "source": {"text": "y"}, "confidence": 0.9, "evil": 1}]}, headers=COORD)
    assert bad.status_code == 422


def test_unevidenced_external_candidate_creates_no_task(client, store):
    from app.schemas.case import CaseCreate
    from app.services import case_service
    case = case_service.create_case(store, store.get("users/USR-2001"), CaseCreate(patient_id="USR-1001"))
    body = {"instructions": [{"type": "TEST", "title": "Chest X-ray", "original_text": "Get a chest X-ray within 5 days.",
                              "source": {"text": "Something else entirely", "page": 1}, "date_type": "RELATIVE",
                              "relative_days": 5, "confidence": 0.99}]}
    r = client.post(f"/cases/{case['case_id']}/extract", json=body, headers=COORD)
    assert r.status_code == 200
    assert store.list("tasks", {"case_id": case["case_id"]}) == []  # BLOCKED -> no task
    assert store.list(f"cases/{case['case_id']}/instructions")[0]["task_recommendation"] == "NO_TASK"
