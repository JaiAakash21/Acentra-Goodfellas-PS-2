"""Object-level isolation: cross-patient and cross-hospital access."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.enums import AuditAction
from app.models.ops import AuditLog
from app.models.tasks import CareTask
from app.services import pipeline_service
from tests.conftest import auth_headers, login


def _run_both(db, seeded):
    pipeline_service.execute_pipeline(
        db, case=seeded["case_1"], document=seeded["doc_1"],
        actor_user_id=None, actor_role="TEST",
    )
    pipeline_service.execute_pipeline(
        db, case=seeded["case_2"], document=seeded["doc_2"],
        actor_user_id=None, actor_role="TEST",
    )


def test_patient_cannot_read_another_patients_profile(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    other_id = seeded["patient_2"].id
    response = client.get(f"/api/v1/patients/{other_id}", headers=auth_headers(session))
    # Privacy-preserving: 404 rather than 403, so existence is not confirmed.
    assert response.status_code == 404


def test_patient_cannot_read_another_patients_plan(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    other_id = seeded["patient_2"].id
    response = client.get(
        f"/api/v1/patients/{other_id}/plan", headers=auth_headers(session)
    )
    assert response.status_code == 404


def test_patient_can_read_own_profile(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    own_id = seeded["patient_1"].id
    response = client.get(f"/api/v1/patients/{own_id}", headers=auth_headers(session))
    assert response.status_code == 200
    assert response.json()["synthetic_mrn"] == "SYN-T-0001"


def test_patient_cannot_read_another_patients_task(client: TestClient, db, seeded):
    _run_both(db, seeded)
    other_task = db.execute(
        select(CareTask).where(
            CareTask.patient_id == seeded["patient_2"].id, CareTask.is_active.is_(True)
        )
    ).scalars().first()
    if other_task is None:
        # The ambiguous case may yield no active task; create the check anyway.
        other_task = db.execute(
            select(CareTask).where(CareTask.patient_id == seeded["patient_2"].id)
        ).scalars().first()
    assert other_task is not None

    session = login(client, "p1@test.local")
    response = client.get(
        f"/api/v1/tasks/{other_task.id}", headers=auth_headers(session)
    )
    assert response.status_code == 404


def test_patient_cannot_complete_another_patients_task(client: TestClient, db, seeded):
    _run_both(db, seeded)
    other_task = db.execute(
        select(CareTask).where(
            CareTask.patient_id == seeded["patient_2"].id, CareTask.is_active.is_(True)
        )
    ).scalars().first()
    if other_task is None:
        return  # nothing active to attack; covered by the read test above

    session = login(client, "p1@test.local")
    response = client.post(
        f"/api/v1/tasks/{other_task.id}/occurrences/2026-10-09_0/complete",
        headers=auth_headers(session),
        json={},
    )
    assert response.status_code == 404


def test_hospital_staff_cannot_read_case_outside_their_scope(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")  # belongs to Hospital A only
    response = client.get(
        f"/api/v1/cases/{seeded['case_2'].id}", headers=auth_headers(session)
    )
    assert response.status_code == 403


def test_hospital_staff_can_read_case_inside_their_scope(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")
    response = client.get(
        f"/api/v1/cases/{seeded['case_1'].id}", headers=auth_headers(session)
    )
    assert response.status_code == 200


def test_case_list_is_scoped_to_the_staff_members_hospital(client: TestClient, seeded):
    session_a = login(client, "staff.a@test.local")
    body_a = client.get("/api/v1/cases", headers=auth_headers(session_a)).json()
    references = {c["case_reference"] for c in body_a["items"]}
    assert references == {"HA-0001"}

    session_b = login(client, "staff.b@test.local")
    body_b = client.get("/api/v1/cases", headers=auth_headers(session_b)).json()
    assert {c["case_reference"] for c in body_b["items"]} == {"HB-0002"}


def test_admin_sees_cases_across_hospitals(client: TestClient, seeded):
    session = login(client, "admin@test.local")
    body = client.get("/api/v1/cases", headers=auth_headers(session)).json()
    assert {c["case_reference"] for c in body["items"]} == {"HA-0001", "HB-0002"}


def test_staff_cannot_run_pipeline_outside_scope(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")
    response = client.post(
        f"/api/v1/cases/{seeded['case_2'].id}/pipeline-runs",
        headers=auth_headers(session),
        json={},
    )
    assert response.status_code == 403


def test_staff_cannot_upload_to_a_case_outside_scope(client: TestClient, seeded):
    session = login(client, "staff.a@test.local")
    response = client.post(
        f"/api/v1/cases/{seeded['case_2'].id}/documents",
        headers=auth_headers(session),
        files={"file": ("summary.txt", b"Discharge summary text for testing purposes only.", "text/plain")},
    )
    assert response.status_code == 403


def test_review_queue_is_hospital_scoped(client: TestClient, db, seeded):
    _run_both(db, seeded)

    session_a = login(client, "staff.a@test.local")
    body_a = client.get("/api/v1/reviews", headers=auth_headers(session_a)).json()
    assert body_a["total"] > 0
    for item in body_a["items"]:
        assert item["hospital_id"] == seeded["hospital_a"].id

    session_b = login(client, "staff.b@test.local")
    body_b = client.get("/api/v1/reviews", headers=auth_headers(session_b)).json()
    for item in body_b["items"]:
        assert item["hospital_id"] == seeded["hospital_b"].id


def test_staff_cannot_decide_a_review_outside_their_scope(client: TestClient, db, seeded):
    _run_both(db, seeded)
    session_b = login(client, "staff.b@test.local")
    hospital_b_reviews = client.get(
        "/api/v1/reviews", headers=auth_headers(session_b)
    ).json()["items"]
    assert hospital_b_reviews

    session_a = login(client, "staff.a@test.local")
    response = client.post(
        f"/api/v1/reviews/{hospital_b_reviews[0]['id']}/approve",
        headers=auth_headers(session_a),
        json={},
    )
    assert response.status_code == 403


def test_patient_cannot_read_evidence_for_another_patient(client: TestClient, db, seeded):
    _run_both(db, seeded)
    from app.models.clinical import EvidenceCitation, ExtractedInstruction

    other_evidence = db.execute(
        select(EvidenceCitation)
        .join(ExtractedInstruction, ExtractedInstruction.id == EvidenceCitation.instruction_id)
        .where(ExtractedInstruction.case_id == seeded["case_2"].id)
    ).scalars().first()
    assert other_evidence is not None

    session = login(client, "p1@test.local")
    response = client.get(
        f"/api/v1/evidence/{other_evidence.id}", headers=auth_headers(session)
    )
    assert response.status_code == 404


def test_audit_log_is_scoped_for_hospital_staff(client: TestClient, db, seeded):
    _run_both(db, seeded)
    session = login(client, "staff.a@test.local")
    body = client.get("/api/v1/admin/audit-logs", headers=auth_headers(session)).json()
    for entry in body["items"]:
        assert entry["hospital_id"] == seeded["hospital_a"].id


def test_notifications_are_private_to_their_owner(client: TestClient, db, seeded):
    _run_both(db, seeded)
    from app.models.ops import Notification

    other = db.execute(
        select(Notification).where(Notification.user_id == seeded["patient_user_2"].id)
    ).scalars().first()
    if other is None:
        return

    session = login(client, "p1@test.local")
    response = client.post(
        f"/api/v1/notifications/{other.id}/read", headers=auth_headers(session)
    )
    assert response.status_code == 404
