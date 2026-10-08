from tests.conftest import COORD, PATIENT, task_by_title

KEY = {"X-Voice-Webhook-Key": "test-key"}
BODY = {"call_id": "CALL-2001", "status": "COMPLETED", "outcome": "CONFIRMED",
        "patient_response": "Yes, I will attend.", "language": "ta"}


def test_valid_callback_recorded_without_changing_status(client, store):
    t = task_by_title(store, "Cardiology follow-up")
    r = client.post(f"/tasks/{t['task_id']}/voice-callback", json=BODY, headers=KEY)
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["status"] == "ACTIVE" and d["voice"]["last_outcome"] == "CONFIRMED" and d["voice"]["attempts"] == 1
    types = [e["event_type"] for e in client.get("/cases/CASE-1001/timeline", headers=COORD).json()["data"]["events"]]
    assert "VOICE_CALL_COMPLETED" in types and "PATIENT_CONFIRMED" in types
    s = client.get("/cases/CASE-1001/execution-summary", headers=COORD).json()["data"]
    assert s["voice_interactions"][0]["outcome"] == "CONFIRMED"


def test_duplicate_call_is_idempotent(client, store):
    t = task_by_title(store, "Cardiology follow-up")["task_id"]
    client.post(f"/tasks/{t}/voice-callback", json=BODY, headers=KEY)
    r = client.post(f"/tasks/{t}/voice-callback", json=BODY, headers=KEY)
    assert r.json()["data"]["duplicate"] is True and r.json()["data"]["voice"]["attempts"] == 1


def test_unknown_task_rejected(client):
    assert client.post("/tasks/TASK-NOPE0000/voice-callback", json=BODY, headers=KEY).status_code == 404


def test_invalid_outcome_and_extra_fields_rejected(client, store):
    t = task_by_title(store, "Cardiology follow-up")["task_id"]
    assert client.post(f"/tasks/{t}/voice-callback", json={**BODY, "outcome": "TAKE_MORE_PILLS"}, headers=KEY).status_code == 422
    assert client.post(f"/tasks/{t}/voice-callback", json={**BODY, "status": "COMPLETED_AND_DONE"}, headers=KEY).status_code == 422
    assert client.post(f"/tasks/{t}/voice-callback", json={**BODY, "new_status": "COMPLETED"}, headers=KEY).status_code == 422


def test_auth_required_and_held_task_rejected(client, store):
    t = task_by_title(store, "Cardiology follow-up")["task_id"]
    assert client.post(f"/tasks/{t}/voice-callback", json=BODY).status_code == 401
    assert client.post(f"/tasks/{t}/voice-callback", json=BODY, headers={"X-Voice-Webhook-Key": "wrong"}).status_code == 401
    assert client.post(f"/tasks/{t}/voice-callback", json=BODY, headers=PATIENT).status_code == 403
    held = task_by_title(store, "Pain Medicine")["task_id"]
    r = client.post(f"/tasks/{held}/voice-callback", json=BODY, headers=KEY)
    assert r.status_code == 409 and r.json()["error"]["code"] == "TASK_NOT_ACTIVE"
