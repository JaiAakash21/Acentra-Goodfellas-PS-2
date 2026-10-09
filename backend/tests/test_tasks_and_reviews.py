"""Review decisions, task activation, occurrences and completion."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agents.coordinator import (
    derive_recurrence,
    occurrence_dates,
    parse_duration_days,
)
from app.models.enums import (
    AuditAction,
    RecurrenceRule,
    ReviewStatus,
    TaskStatus,
    TaskType,
)
from app.models.ops import AuditLog, Review
from app.models.tasks import CareTask, TaskCompletion
from app.services import pipeline_service, task_service
from tests.conftest import auth_headers, login


def run_case1(db, seeded):
    return pipeline_service.execute_pipeline(
        db, case=seeded["case_1"], document=seeded["doc_1"],
        actor_user_id=None, actor_role="TEST",
    )


# --- Recurrence derivation -------------------------------------------------


@pytest.mark.parametrize(
    "frequency,expected,slots",
    [
        ("once daily", RecurrenceRule.DAILY, 1),
        ("twice daily", RecurrenceRule.TWICE_DAILY, 2),
        ("three times a day", RecurrenceRule.THRICE_DAILY, 3),
        ("four times a day", RecurrenceRule.FOUR_TIMES_DAILY, 4),
        ("every other day", RecurrenceRule.EVERY_OTHER_DAY, 1),
        ("weekly", RecurrenceRule.WEEKLY, 1),
        ("every 8 hours", RecurrenceRule.THRICE_DAILY, 3),
    ],
)
def test_frequency_maps_to_recurrence(frequency, expected, slots):
    rule, slot_list = derive_recurrence(frequency, None)
    assert rule == expected
    assert slot_list is not None and len(slot_list) == slots


def test_absent_frequency_creates_no_schedule():
    """Without stated frequency there is no recurring reminder at all."""
    rule, slots = derive_recurrence(None, None)
    assert rule == RecurrenceRule.NONE
    assert slots is None


def test_stated_timing_overrides_the_default_slot():
    _, slots = derive_recurrence("once daily", "at bedtime")
    assert slots == ["21:00"]


def test_duration_parsing_never_invents_a_length():
    assert parse_duration_days("for 30 days") == 30
    assert parse_duration_days("for 2 weeks") == 14
    assert parse_duration_days(None) is None
    assert parse_duration_days("lifelong") is None
    assert parse_duration_days("as advised") is None


def test_occurrence_expansion_respects_the_window():
    days = occurrence_dates(
        recurrence=RecurrenceRule.DAILY,
        start=date(2026, 10, 1),
        end=date(2026, 10, 10),
        due_date=None,
        window_start=date(2026, 10, 5),
        window_end=date(2026, 10, 7),
    )
    assert days == [date(2026, 10, 5), date(2026, 10, 6), date(2026, 10, 7)]


def test_every_other_day_keeps_its_phase():
    days = occurrence_dates(
        recurrence=RecurrenceRule.EVERY_OTHER_DAY,
        start=date(2026, 10, 1),
        end=date(2026, 10, 9),
        due_date=None,
        window_start=date(2026, 10, 4),
        window_end=date(2026, 10, 8),
    )
    assert days == [date(2026, 10, 5), date(2026, 10, 7)]


def test_open_ended_course_only_expands_to_the_window_edge():
    days = occurrence_dates(
        recurrence=RecurrenceRule.DAILY,
        start=date(2026, 10, 1),
        end=None,
        due_date=None,
        window_start=date(2026, 10, 1),
        window_end=date(2026, 10, 3),
    )
    assert days == [date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 3)]


# --- Review decisions ------------------------------------------------------


def test_only_approved_tasks_become_visible_to_the_patient(client, db, seeded):
    run_case1(db, seeded)

    session = login(client, "p1@test.local")
    visible = client.get("/api/v1/tasks", headers=auth_headers(session)).json()
    visible_ids = {t["id"] for t in visible}

    inactive = db.execute(
        select(CareTask).where(
            CareTask.case_id == seeded["case_1"].id, CareTask.is_active.is_(False)
        )
    ).scalars().all()
    for task in inactive:
        assert task.id not in visible_ids


def test_approving_a_review_activates_its_task(client, db, seeded):
    run_case1(db, seeded)

    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = next(
        r for r in reviews
        if r["instruction"] and r["instruction"]["instruction_type"] != "WARNING_SIGN"
    )

    response = client.post(
        f"/api/v1/reviews/{target['id']}/approve",
        headers=auth_headers(staff),
        json={
            "notes": "Checked against the chart.",
            "assigned_date": "2026-10-20",
            "assigned_date_reason": "Clinic confirmed this slot by phone.",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "APPROVED"

    task = db.execute(
        select(CareTask).where(CareTask.instruction_id == target["instruction"]["id"])
    ).scalars().first()
    db.refresh(task)
    assert task.is_active is True
    assert task.status == TaskStatus.PENDING
    assert task.activated_by_user_id == seeded["staff_a"].id

    patient = login(client, "p1@test.local")
    patient_tasks = client.get(
        "/api/v1/tasks", headers=auth_headers(patient)
    )
    assert patient_tasks.status_code == 200, patient_tasks.text
    assert any(
        patient_task["instruction_id"] == target["instruction"]["id"]
        for patient_task in patient_tasks.json()
    )


def test_assigning_a_date_requires_a_reason(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = next(r for r in reviews if r["instruction"])

    response = client.post(
        f"/api/v1/reviews/{target['id']}/approve",
        headers=auth_headers(staff),
        json={"assigned_date": "2026-10-20"},
    )
    assert response.status_code == 422
    assert "reason" in response.json()["error"]["message"].lower()


def test_edit_approve_rejects_fields_that_are_not_editable(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = next(
        r for r in reviews
        if r["instruction"] and r["instruction"]["instruction_type"] == "TEST"
    )

    response = client.post(
        f"/api/v1/reviews/{target['id']}/edit-approve",
        headers=auth_headers(staff),
        json={"edits": {"raw_text": "rewritten source text"}},
    )
    assert response.status_code == 422
    assert "raw_text" in str(response.json()["error"]["details"])


def test_edit_approve_keeps_the_original_evidence_immutable(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = next(
        r for r in reviews
        if r["instruction"] and r["instruction"]["instruction_type"] == "TEST"
    )
    original_quote = target["source_evidence_quote"]

    response = client.post(
        f"/api/v1/reviews/{target['id']}/edit-approve",
        headers=auth_headers(staff),
        json={
            "edits": {"preparation_text": "Fast for 10 hours"},
            "notes": "Lab confirmed the preparation.",
            "assigned_date": "2026-10-26",
            "assigned_date_reason": "Matches the lab's next available slot.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "EDIT_APPROVED"
    assert body["reviewer_edits"]["preparation_text"] == "Fast for 10 hours"
    # The quote the decision was based on is unchanged.
    assert body["source_evidence_quote"] == original_quote


def test_rejecting_a_review_cancels_its_task(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = next(
        r for r in reviews
        if r["instruction"] and r["instruction"]["instruction_type"] != "WARNING_SIGN"
    )

    response = client.post(
        f"/api/v1/reviews/{target['id']}/reject",
        headers=auth_headers(staff),
        json={"notes": "Not applicable to this patient."},
    )
    assert response.status_code == 200

    task = db.execute(
        select(CareTask).where(CareTask.instruction_id == target["instruction"]["id"])
    ).scalars().first()
    if task is not None:
        db.refresh(task)
        assert task.is_active is False
        assert task.status == TaskStatus.CANCELLED


def test_clarification_keeps_the_item_hidden(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = next(r for r in reviews if r["instruction"])

    response = client.post(
        f"/api/v1/reviews/{target['id']}/request-clarification",
        headers=auth_headers(staff),
        json={"clarification_request": "Which dose was intended?"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "CLARIFICATION_REQUESTED"

    task = db.execute(
        select(CareTask).where(CareTask.instruction_id == target["instruction"]["id"])
    ).scalars().first()
    if task is not None:
        db.refresh(task)
        assert task.is_active is False


def test_a_review_cannot_be_decided_twice(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    target = reviews[0]

    first = client.post(
        f"/api/v1/reviews/{target['id']}/reject",
        headers=auth_headers(staff),
        json={"notes": "Duplicate of another entry."},
    )
    assert first.status_code == 200

    second = client.post(
        f"/api/v1/reviews/{target['id']}/reject",
        headers=auth_headers(staff),
        json={"notes": "Trying again."},
    )
    assert second.status_code == 409


def test_review_decision_is_audited(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    reviews = client.get("/api/v1/reviews", headers=auth_headers(staff)).json()["items"]
    client.post(
        f"/api/v1/reviews/{reviews[0]['id']}/reject",
        headers=auth_headers(staff),
        json={"notes": "Not applicable."},
    )
    events = db.execute(
        select(AuditLog).where(AuditLog.action == AuditAction.REVIEW_DECISION)
    ).scalars().all()
    assert len(events) == 1
    assert events[0].actor_user_id == seeded["staff_a"].id


# --- Completion ------------------------------------------------------------


def _first_today_occurrence(client, session):
    body = client.get("/api/v1/tasks/today", headers=auth_headers(session)).json()
    assert body["occurrences"], "expected at least one occurrence today"
    return body["occurrences"][0]


def test_completion_persists_and_updates_progress(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, session)

    response = client.post(
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/{occurrence['occurrence_key']}/complete",
        headers=auth_headers(session),
        json={"note": "Taken"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["completion"]["source"] == "PATIENT_SELF_REPORT"
    assert "self-reported" in body["notice"].lower()

    stored = db.execute(
        select(TaskCompletion).where(
            TaskCompletion.task_id == occurrence["task_id"],
            TaskCompletion.occurrence_key == occurrence["occurrence_key"],
        )
    ).scalars().first()
    assert stored is not None

    refreshed = client.get("/api/v1/tasks/today", headers=auth_headers(session)).json()
    matching = next(
        o for o in refreshed["occurrences"]
        if o["occurrence_key"] == occurrence["occurrence_key"]
        and o["task_id"] == occurrence["task_id"]
    )
    assert matching["is_completed"] is True


def test_hospital_case_tasks_show_patient_reported_completions(client, db, seeded):
    run_case1(db, seeded)
    staff = login(client, "staff.a@test.local")
    patient = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, patient)

    initial = client.get(
        f"/api/v1/cases/{seeded['case_1'].id}/tasks",
        headers=auth_headers(staff),
    )
    assert initial.status_code == 200, initial.text
    initial_task = next(
        task for task in initial.json() if task["id"] == occurrence["task_id"]
    )
    assert initial_task["patient_completion_count"] == 0
    assert initial_task["latest_patient_completion_at"] is None

    completion = client.post(
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/"
        f"{occurrence['occurrence_key']}/complete",
        headers=auth_headers(patient),
        json={},
    )
    assert completion.status_code == 201, completion.text

    refreshed = client.get(
        f"/api/v1/cases/{seeded['case_1'].id}/tasks",
        headers=auth_headers(staff),
    )
    assert refreshed.status_code == 200, refreshed.text
    completed_task = next(
        task for task in refreshed.json() if task["id"] == occurrence["task_id"]
    )
    assert completed_task["patient_completion_count"] == 1
    assert completed_task["latest_patient_completion_date"] == occurrence["occurrence_date"]
    assert completed_task["latest_patient_completion_at"] is not None


def test_duplicate_completion_is_prevented(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, session)
    url = (
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/"
        f"{occurrence['occurrence_key']}/complete"
    )

    assert client.post(url, headers=auth_headers(session), json={}).status_code == 201
    second = client.post(url, headers=auth_headers(session), json={})
    assert second.status_code == 409

    rows = db.execute(
        select(TaskCompletion).where(
            TaskCompletion.task_id == occurrence["task_id"],
            TaskCompletion.occurrence_key == occurrence["occurrence_key"],
        )
    ).scalars().all()
    assert len(rows) == 1


def test_completion_does_not_modify_the_medication_instruction(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, session)

    task = db.get(CareTask, occurrence["task_id"])
    instruction_id = task.instruction_id
    from app.models.clinical import ExtractedInstruction

    before = db.get(ExtractedInstruction, instruction_id)
    snapshot = (before.raw_text, dict(before.payload or {}), before.status)

    client.post(
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/{occurrence['occurrence_key']}/complete",
        headers=auth_headers(session),
        json={},
    )
    db.expire_all()
    after = db.get(ExtractedInstruction, instruction_id)
    assert (after.raw_text, dict(after.payload or {}), after.status) == snapshot


def test_future_occurrence_cannot_be_completed(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, session)
    future = (date.today() + timedelta(days=5)).isoformat()

    response = client.post(
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/{future}_0/complete",
        headers=auth_headers(session),
        json={},
    )
    assert response.status_code == 422


def test_invalid_occurrence_key_is_rejected(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, session)

    response = client.post(
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/not-a-key/complete",
        headers=auth_headers(session),
        json={},
    )
    assert response.status_code == 422


def test_completion_is_audited(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    occurrence = _first_today_occurrence(client, session)
    client.post(
        f"/api/v1/tasks/{occurrence['task_id']}/occurrences/{occurrence['occurrence_key']}/complete",
        headers=auth_headers(session),
        json={},
    )
    events = db.execute(
        select(AuditLog).where(AuditLog.action == AuditAction.TASK_COMPLETED)
    ).scalars().all()
    assert len(events) == 1


def test_calendar_returns_day_counts(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    start = date.today().isoformat()
    end = (date.today() + timedelta(days=14)).isoformat()
    response = client.get(
        f"/api/v1/calendar?start_date={start}&end_date={end}",
        headers=auth_headers(session),
    )
    assert response.status_code == 200
    days = response.json()
    assert days
    assert all("total" in d and "types" in d for d in days)


def test_calendar_range_is_bounded(client, db, seeded):
    run_case1(db, seeded)
    session = login(client, "p1@test.local")
    start = date.today().isoformat()
    end = (date.today() + timedelta(days=365)).isoformat()
    response = client.get(
        f"/api/v1/calendar?start_date={start}&end_date={end}",
        headers=auth_headers(session),
    )
    assert response.status_code == 422
