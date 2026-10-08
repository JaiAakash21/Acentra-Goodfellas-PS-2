from tests.conftest import ADMIN, COORD, OTHER, PATIENT, REVIEWER, task_by_title


def test_patient_own_case_allowed_other_denied(client):
    assert client.get("/cases/CASE-1001", headers=PATIENT).status_code == 200
    assert client.get("/cases/CASE-1001", headers=OTHER).status_code == 403
    assert client.get("/tasks?case_id=CASE-1001", headers=OTHER).status_code == 403


def test_patient_cannot_touch_other_patients_task(client, store):
    tid = task_by_title(store, "CBC test")["task_id"]
    assert client.patch(f"/tasks/{tid}", json={"status": "COMPLETED"}, headers=OTHER).status_code == 403


def test_reviewer_can_resolve_patient_cannot(client):
    rid = client.get("/reviews", headers=REVIEWER).json()["data"][0]["review_id"]
    assert client.get("/reviews", headers=PATIENT).status_code == 403
    assert client.post(f"/reviews/{rid}/resolve", json={"action": "APPROVE"}, headers=PATIENT).status_code == 403
    assert client.post(f"/reviews/{rid}/resolve", json={"action": "APPROVE"}, headers=COORD).status_code == 403
    assert client.post(f"/reviews/{rid}/resolve", json={"action": "APPROVE", "reviewer_id": "USR-9999"}, headers=REVIEWER).status_code == 403
    assert client.post(f"/reviews/{rid}/resolve", json={"action": "APPROVE"}, headers=REVIEWER).status_code == 200


def test_audit_and_summary_not_for_patients(client):
    assert client.get("/audit/CASE-1001", headers=PATIENT).status_code == 403
    assert client.get("/cases/CASE-1001/execution-summary", headers=PATIENT).status_code == 403
    assert client.get("/audit/CASE-1001", headers=ADMIN).status_code == 200


def test_unauthenticated_and_unknown_users_rejected(client):
    assert client.get("/cases/CASE-1001").status_code == 401
    assert client.get("/cases/CASE-1001", headers={"X-User-Id": "USR-0000"}).status_code == 401


def test_only_staff_create_cases_and_admin_manages_users(client):
    assert client.post("/cases", json={"patient_id": "USR-1001"}, headers=PATIENT).status_code == 403
    assert client.post("/cases", json={"patient_id": "USR-1001"}, headers=COORD).status_code == 201
    u = {"name": "New", "email": "n@example.com", "role": "PATIENT"}
    assert client.post("/users", json=u, headers=COORD).status_code == 403
    assert client.post("/users", json=u, headers=ADMIN).status_code == 201


def test_reviewer_only_sees_cases_with_review_items(client, store):
    assert client.get("/cases/CASE-1001", headers=REVIEWER).status_code == 200
    c = client.post("/cases", json={"patient_id": "USR-1001"}, headers=COORD).json()["data"]["case_id"]
    assert client.get(f"/cases/{c}", headers=REVIEWER).status_code == 403


def test_health_and_cors_not_wildcard(client):
    assert client.get("/health").json() == {"status": "ok", "database": "connected", "backend": "memory"}
    r = client.options("/tasks", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
    r = client.options("/tasks", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers
