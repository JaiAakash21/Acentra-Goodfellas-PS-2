"""
CareBridge - Synthetic Cloud Firestore Seeding & Verification Script
Seeds canonical collections:
- users/{uid}
- patients/{patientId}
- cases/{caseId}
- cases/{caseId}/instructions/{instructionId}
- cases/{caseId}/tasks/{taskId}
- cases/{caseId}/reviews/{reviewId}
- cases/{caseId}/execution/{eventId}
- cases/{caseId}/audit/{eventId}
- providers/{providerId} (Cardiology, Physiotherapy, Laboratory, General Medicine)
- knowledge/{knowledgeId}
"""

import sys
import os
from datetime import datetime, timezone

# Add workspace root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def run_seed():
    from backend.app.config import get_settings
    from backend.app.integrations.firebase import init_firebase, _firebase_initialized

    settings = get_settings()
    init_firebase()

    if not _firebase_initialized:
        print("[SEED] Firebase Admin credential not provisioned.")
        print(f"[SEED] Expected key at: {settings.credentials_path or 'backend/serviceAccountKey.json'}")
        print("[SEED] Skipping live Cloud Firestore seed until credential is provided.")
        return False

    from backend.app.integrations.firebase import get_db

    db = get_db()
    print(f"[SEED] Connected to Cloud Firestore for project '{settings.FIREBASE_PROJECT_ID}'.")
    now_iso = datetime.now(timezone.utc).isoformat()

    # 1. Users
    users_data = [
        {"uid": "synth-patient-a", "role": "PATIENT", "email": "synth.patient.a@carebridge.test", "patient_id": "PT-SYNTH-ALICE"},
        {"uid": "synth-patient-b", "role": "PATIENT", "email": "synth.patient.b@carebridge.test", "patient_id": "PT-SYNTH-BOB"},
        {"uid": "synth-coordinator-01", "role": "COORDINATOR", "email": "synth.coordinator@carebridge.test"},
        {"uid": "synth-reviewer-01", "role": "REVIEWER", "email": "synth.reviewer@carebridge.test"},
        {"uid": "synth-admin-01", "role": "ADMIN", "email": "synth.admin@carebridge.test"},
    ]
    for u in users_data:
        db.collection("users").document(u["uid"]).set(u)
    print(f"[SEED] Seeded {len(users_data)} users.")

    # 2. Patients
    patients_data = [
        {"patient_id": "PT-SYNTH-ALICE", "name": "Synthetic Alice Smith", "mrn": "MRN-SYNTH-A101", "active_case_id": "CASE-SYNTH-A101"},
        {"patient_id": "PT-SYNTH-BOB", "name": "Synthetic Bob Jones", "mrn": "MRN-SYNTH-B202", "active_case_id": "CASE-SYNTH-B202"},
    ]
    for p in patients_data:
        db.collection("patients").document(p["patient_id"]).set(p)
    print(f"[SEED] Seeded {len(patients_data)} patients.")

    # 3. Providers (Cardiology, Physiotherapy, Laboratory, General Medicine)
    providers_data = [
        {"provider_id": "PROV-CARD-01", "name": "Synthetic Heart Care Clinic", "specialty": "Cardiology", "phone": "555-0101", "synthetic": True},
        {"provider_id": "PROV-PHYS-02", "name": "Synthetic Recovery Physical Therapy", "specialty": "Physiotherapy", "phone": "555-0102", "synthetic": True},
        {"provider_id": "PROV-LAB-03", "name": "Synthetic Metro Diagnostics Laboratory", "specialty": "Laboratory", "phone": "555-0103", "synthetic": True},
        {"provider_id": "PROV-GEN-04", "name": "Synthetic General Medical Center", "specialty": "General Medicine", "phone": "555-0104", "synthetic": True},
    ]
    for prov in providers_data:
        db.collection("providers").document(prov["provider_id"]).set(prov)
    print(f"[SEED] Seeded {len(providers_data)} providers.")

    # 4. Cases & Subcollections
    # CASE A (Patient A)
    case_a_ref = db.collection("cases").document("CASE-SYNTH-A101")
    case_a_ref.set({
        "case_id": "CASE-SYNTH-A101",
        "patient_id": "PT-SYNTH-ALICE",
        "primary_diagnosis": "Congestive Heart Failure exacerbation",
        "discharge_date": "2026-10-14",
        "status": "active",
        "created_at": now_iso,
    })

    # Instructions for Case A
    case_a_ref.collection("instructions").document("INST-A-01").set({
        "instruction_id": "INST-A-01",
        "title": "Low Sodium Diet (2000mg/day)",
        "category": "diet",
        "source_document": "discharge_orders_cardiology.pdf",
        "evidence_text": "Sodium restriction indicated for Stage C heart failure.",
        "confidence_score": 0.99,
        "requires_review": False,
    })

    # Tasks for Case A (Appointment, Medication Titration [clinical sensitive], Transportation [completed])
    case_a_ref.collection("tasks").document("TASK-A-01").set({
        "task_id": "TASK-A-01",
        "title": "Schedule 7-day Cardiology Clinic Visit",
        "category": "appointment",
        "status": "pending",
        "requires_human_review": False,
        "is_clinical": False,
    })
    case_a_ref.collection("tasks").document("TASK-A-02").set({
        "task_id": "TASK-A-02",
        "title": "Titrate Beta-Blocker to 25mg BID",
        "category": "medication",
        "status": "pending_review",
        "requires_human_review": True,
        "is_clinical": True,
    })
    case_a_ref.collection("tasks").document("TASK-A-03").set({
        "task_id": "TASK-A-03",
        "title": "Confirm Post-Discharge Pharmacy Transportation",
        "category": "transportation",
        "status": "completed",
        "requires_human_review": False,
        "is_clinical": False,
    })

    # Reviews for Case A (Pending review on TASK-A-02)
    case_a_ref.collection("reviews").document("REV-A-01").set({
        "review_id": "REV-A-01",
        "task_id": "TASK-A-02",
        "case_id": "CASE-SYNTH-A101",
        "status": "pending",
        "created_at": now_iso,
        "reviewer_id": None,
    })

    # Execution event for Case A
    case_a_ref.collection("execution").document("EVT-A-01").set({
        "event_id": "EVT-A-01",
        "event_type": "TASK_COMPLETED",
        "task_id": "TASK-A-03",
        "timestamp": now_iso,
    })

    # Audit event for Case A
    case_a_ref.collection("audit").document("AUDIT-A-01").set({
        "audit_id": "AUDIT-A-01",
        "action": "CASE_CREATED",
        "actor": "synth-coordinator-01",
        "timestamp": now_iso,
    })

    # CASE B (Patient B)
    case_b_ref = db.collection("cases").document("CASE-SYNTH-B202")
    case_b_ref.set({
        "case_id": "CASE-SYNTH-B202",
        "patient_id": "PT-SYNTH-BOB",
        "primary_diagnosis": "Total Knee Arthroplasty recovery",
        "discharge_date": "2026-10-18",
        "status": "active",
        "created_at": now_iso,
    })
    case_b_ref.collection("tasks").document("TASK-B-01").set({
        "task_id": "TASK-B-01",
        "title": "Initial Physical Therapy Session",
        "category": "therapy",
        "status": "pending",
        "requires_human_review": False,
    })

    # 5. Knowledge Wiki
    db.collection("knowledge").document("DOC-CHF-01").set({
        "knowledge_id": "DOC-CHF-01",
        "title": "Heart Failure Self-Care Guidelines",
        "category": "cardiology",
        "content": "Daily weights, fluid management, symptom monitoring.",
    })

    print("[SEED] Successfully seeded cases, subcollections, and knowledge.")

    # 6. Verify Write -> Read -> Update round-trip
    test_doc = db.collection("cases").document("CASE-SYNTH-A101").get()
    if not test_doc.exists:
        raise RuntimeError("Verification failed: CASE-SYNTH-A101 was not found after write.")
    print(f"[VERIFY] Read back CASE-SYNTH-A101: diagnosis='{test_doc.to_dict().get('primary_diagnosis')}'")

    case_a_ref.update({"last_verified_at": now_iso})
    updated_doc = case_a_ref.get()
    if not updated_doc.to_dict().get("last_verified_at"):
        raise RuntimeError("Verification failed: CASE-SYNTH-A101 update did not persist.")
    print("[VERIFY] Cloud Firestore write -> read -> update round-trip PASSED.")

    return True


if __name__ == "__main__":
    success = run_seed()
    sys.exit(0 if success else 1)
