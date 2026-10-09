"""Creating synthetic patients, and the full add-patient-then-upload flow."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.enums import AuditAction, UserRole
from app.models.identity import Patient, User
from app.models.ops import AuditLog
from tests.conftest import TEST_PASSWORD, auth_headers, login

NEW_PATIENT_PASSWORD = "NewPatient#2026"


def test_staff_can_create_a_patient_with_generated_mrn(client: TestClient, db, seeded):
    session = login(client, "staff.a@test.local")
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={
            "hospital_id": seeded["hospital_a"].id,
            "full_name": "Test New Patient",
            "preferred_language": "ta",
            "city": "Chennai",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["patient"]["is_synthetic"] is True
    assert body["patient"]["synthetic_mrn"].startswith("SYN-")
    assert body["login_email"] is None
    assert "synthetic" in body["notice"].lower()

    stored = db.get(Patient, body["patient"]["id"])
    assert stored is not None and stored.hospital_id == seeded["hospital_a"].id


def test_creating_a_patient_is_audited(client: TestClient, db, seeded):
    session = login(client, "staff.a@test.local")
    client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={"hospital_id": seeded["hospital_a"].id, "full_name": "Audited Patient"},
    )
    events = db.execute(
        select(AuditLog).where(AuditLog.action == AuditAction.PATIENT_CREATED)
    ).scalars().all()
    assert len(events) == 1
    assert events[0].actor_user_id == seeded["staff_a"].id


def test_patient_can_be_created_with_a_working_login(client: TestClient, db, seeded):
    session = login(client, "staff.a@test.local")
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={
            "hospital_id": seeded["hospital_a"].id,
            "full_name": "Patient With Login",
            "login_email": "new.patient@carebridge.local",
            "login_password": NEW_PATIENT_PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["login_email"] == "new.patient@carebridge.local"

    account = db.execute(
        select(User).where(User.email == "new.patient@carebridge.local")
    ).scalar_one_or_none()
    assert account is not None and account.role == UserRole.PATIENT

    # The new account can actually sign in and reach its own (empty) plan.
    new_session = login(client, "new.patient@carebridge.local", NEW_PATIENT_PASSWORD)
    assert new_session["user"]["patient_id"] is not None
    plan = client.get("/api/v1/patients/me/plan", headers=auth_headers(new_session))
    assert plan.status_code == 200
    assert plan.json()["case_id"] is None


def test_login_requires_both_email_and_password(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={
            "hospital_id": seeded["hospital_a"].id,
            "full_name": "Half Login",
            "login_email": "half@carebridge.local",
        },
    )
    assert response.status_code == 422
    assert "password" in response.json()["error"]["message"].lower()


def test_weak_patient_password_is_rejected(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={
            "hospital_id": seeded["hospital_a"].id,
            "full_name": "Weak Password",
            "login_email": "weak@carebridge.local",
            "login_password": "password12",
        },
    )
    # Either the length/content policy or the common-password check fires.
    assert response.status_code == 422


def test_identifier_must_be_marked_synthetic(client: TestClient, seeded):
    """A real-looking MRN is refused, so records cannot be mistaken for real."""
    session = login(client, "staff.a@test.local")
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={
            "hospital_id": seeded["hospital_a"].id,
            "full_name": "Real Looking MRN",
            "synthetic_mrn": "MRN-100233",
        },
    )
    assert response.status_code == 422
    assert "SYN-" in response.json()["error"]["message"]


def test_duplicate_identifier_is_rejected(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")
    payload = {
        "hospital_id": seeded["hospital_a"].id,
        "full_name": "Duplicate MRN",
        "synthetic_mrn": "SYN-DUP-0001",
    }
    assert client.post(
        "/api/v1/patients", headers=auth_headers(session), json=payload
    ).status_code == 201
    second = client.post(
        "/api/v1/patients", headers=auth_headers(session), json=payload
    )
    assert second.status_code == 409


def test_staff_cannot_create_a_patient_outside_their_hospital(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")  # Hospital A only
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={"hospital_id": seeded["hospital_b"].id, "full_name": "Wrong Hospital"},
    )
    assert response.status_code == 403


def test_patient_cannot_create_a_patient(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    response = client.post(
        "/api/v1/patients",
        headers=auth_headers(session),
        json={"hospital_id": seeded["hospital_a"].id, "full_name": "Not Allowed"},
    )
    assert response.status_code == 403


def test_full_new_patient_to_plan_flow(client: TestClient, db, seeded):
    """New patient → case → upload → pipeline → the patient sees their plan."""
    staff = login(client, "staff.a@test.local")

    created = client.post(
        "/api/v1/patients",
        headers=auth_headers(staff),
        json={
            "hospital_id": seeded["hospital_a"].id,
            "full_name": "End To End Patient",
            "preferred_language": "en",
            "login_email": "e2e.patient@carebridge.local",
            "login_password": NEW_PATIENT_PASSWORD,
        },
    ).json()
    patient_id = created["patient"]["id"]

    case = client.post(
        "/api/v1/cases",
        headers=auth_headers(staff),
        json={
            "patient_id": patient_id,
            "hospital_id": seeded["hospital_a"].id,
            "department": "Cardiology",
        },
    )
    assert case.status_code == 201, case.text
    case_id = case.json()["id"]

    from tests.conftest import FIXTURES

    summary = (FIXTURES / "cardiology_summary.txt").read_bytes()
    upload = client.post(
        f"/api/v1/cases/{case_id}/documents",
        headers=auth_headers(staff),
        files={"file": ("summary.txt", summary, "text/plain")},
    )
    assert upload.status_code == 201, upload.text

    run = client.post(
        f"/api/v1/cases/{case_id}/pipeline-runs", headers=auth_headers(staff), json={}
    )
    assert run.status_code == 201, run.text
    run_body = run.json()
    assert run_body["status"] in ("COMPLETED", "COMPLETED_WITH_REVIEW")
    assert run_body["instructions_extracted"] > 0
    assert run_body["tasks_created"] > 0

    # The new patient can now sign in and see the plan built from their summary.
    patient_session = login(client, "e2e.patient@carebridge.local", NEW_PATIENT_PASSWORD)
    tasks = client.get("/api/v1/tasks", headers=auth_headers(patient_session)).json()
    assert len(tasks) > 0
    assert all(task["is_active"] for task in tasks)

    plan = client.get(
        "/api/v1/patients/me/plan", headers=auth_headers(patient_session)
    ).json()
    assert plan["case_id"] == case_id
    assert len(plan["warning_signs"]) > 0
