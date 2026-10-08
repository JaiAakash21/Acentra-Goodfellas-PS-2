"""Seed the golden-demo dataset (synthetic only).

    python -m scripts.seed_demo_data            # seed users, providers, the demo case, run extraction
    python -m scripts.seed_demo_data --simulate # also: patient completes CBC + a voice call confirms cardiology
"""
from __future__ import annotations

import sys

from app.schemas.case import CaseCreate, ExtractRequest
from app.schemas.task import TaskPatch
from app.schemas.voice import VoiceCallback
from app.services import case_service, task_service, voice_service
from app.services.audit_service import VOICE_AGENT
from app.store import SERVER_TS, set_op

DEMO_TEXT = """DISCHARGE SUMMARY (SYNTHETIC - DEMO DATA)
Patient: Demo Patient   Ward: General Medicine

## Diagnosis
Community-acquired pneumonia, improving.

[Page 1]
## Medications
Continue amoxicillin 500 mg twice daily for 5 days.
Take pain medicine as needed.

[Page 2]
## Follow-up Plan
Follow up with cardiology within 14 days.
Get a CBC blood test within 3 days.
Physiotherapy referral for breathing exercises.

## Warning Signs
Seek emergency care if you have chest pain or severe breathlessness.
"""

USERS = [
    ("USR-1001", "Demo Patient", "patient@example.com", "PATIENT"),
    ("USR-1002", "Other Patient", "patient2@example.com", "PATIENT"),
    ("USR-2001", "Demo Coordinator", "coordinator@example.com", "COORDINATOR"),
    ("USR-3001", "Demo Reviewer", "reviewer@example.com", "REVIEWER"),
    ("USR-9001", "Demo Admin", "admin@example.com", "ADMIN"),
]
PROVIDERS = [
    ("PROV-1001", "Synthetic Heart Clinic", "Cardiology", ["cardiology", "cardiac"], ["en", "ta"], "Chennai"),
    ("PROV-1002", "Synthetic Physio Centre", "Physiotherapy", ["physiotherapy", "physio"], ["en", "ta"], "Chennai"),
    ("PROV-1003", "Synthetic Diagnostics Lab", "Laboratory", ["cbc", "blood test", "lab"], ["en"], "Chennai"),
]
CASE_ID, DOC_ID = "CASE-1001", "DOC-1001"


def seed(store, simulate: bool = False) -> dict:
    for uid, name, email, role in USERS:
        if store.get(f"users/{uid}") is None:
            store.apply([set_op(f"users/{uid}", {"user_id": uid, "firebase_uid": None, "name": name, "email": email,
                                                 "role": role, "case_ids": [], "language": "en", "active": True,
                                                 "created_at": SERVER_TS, "updated_at": SERVER_TS})])
    for pid, name, spec, kw, langs, city in PROVIDERS:
        store.apply([set_op(f"providers/{pid}", {"provider_id": pid, "name": name, "specialty": spec, "keywords": kw,
                                                 "languages": langs, "city": city, "synthetic": True, "active": True})])
    coordinator = store.get("users/USR-2001")
    if store.get(f"cases/{CASE_ID}") is None:
        case_service.create_case(store, coordinator, CaseCreate(
            patient_id="USR-1001", title="Post-discharge follow-up plan", summary="Synthetic discharge case",
            filename="discharge_summary.pdf", page_count=2, document_text=DEMO_TEXT), CASE_ID, DOC_ID)
    case = store.get(f"cases/{CASE_ID}")
    if case["workflow_state"] == "INGEST":
        case_service.extract_case(store, coordinator, CASE_ID, ExtractRequest())
    if simulate:
        patient = store.get("users/USR-1001")
        tasks = {t["title"]: t for t in store.list("tasks", {"case_id": CASE_ID})}
        cbc, cardio = tasks.get("CBC test"), tasks.get("Cardiology follow-up")
        if cardio and cardio["status"] == "ACTIVE" and cardio["voice"]["attempts"] == 0:
            voice_service.process_callback(store, cardio["task_id"], VoiceCallback(
                call_id="CALL-1001", status="COMPLETED", outcome="CONFIRMED", patient_response="Yes, I will attend.",
                language="ta"), VOICE_AGENT)
        if cbc and cbc["status"] == "ACTIVE":
            task_service.patch_task(store, patient, cbc["task_id"], TaskPatch(status="COMPLETED"))
    return {"case_id": CASE_ID, "tasks": len(store.list("tasks", {"case_id": CASE_ID})),
            "reviews": len(store.list("reviews", {"case_id": CASE_ID}))}


if __name__ == "__main__":
    from app.store import get_store
    s = get_store()
    print(f"Seeding into: {s.backend}")
    print(seed(s, simulate="--simulate" in sys.argv))
