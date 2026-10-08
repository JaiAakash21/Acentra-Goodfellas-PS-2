import sys
import os
import json

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from backend.app.config import settings
settings.FIREBASE_ENABLED = False  # Use canonical local in-memory Firestore

from backend.app.main import app
from backend.app.integrations.firebase import _mock_firestore

client = TestClient(app)

def run_acceptance_suite():
    _mock_firestore.clear()
    results = []

    def record(test_id, feature, expected, actual, passed, details=""):
        status = "PASS" if passed else "FAIL"
        results.append({
            "test_id": test_id,
            "feature": feature,
            "expected": expected,
            "actual": actual,
            "status": status,
            "details": details,
        })
        print(f"[{status}] {test_id} - {feature}: {actual}")

    # Headers for synthetic actors
    admin_hdr = {"Authorization": "Bearer mock:ADMIN:admin-01"}
    coord_hdr = {"Authorization": "Bearer mock:COORDINATOR:coord-01"}
    rev_hdr = {"Authorization": "Bearer mock:REVIEWER:reviewer-01"}
    patient_a_hdr = {"Authorization": "Bearer mock:PATIENT:PT-ALICE-01", "x-patient-id": "PT-ALICE-01"}
    patient_b_hdr = {"Authorization": "Bearer mock:PATIENT:PT-BOB-02", "x-patient-id": "PT-BOB-02"}

    # 1. Health check & Firebase status
    h_res = client.get("/health")
    record("HEALTH-01", "Service Health Check", "status: healthy", f"status: {h_res.json().get('status')}", h_res.status_code == 200)

    fb_h_res = client.get("/api/v1/integrations/firebase/health")
    fb_data = fb_h_res.json()
    record("FIREBASE-01", "Firebase Health Endpoint", "firestore_available: true", f"available: {fb_data.get('firestore_available')}", fb_data.get("firestore_available") is True)

    # 2. Case Creation & Patient Isolation
    case_a_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-ALICE-01",
        "synthetic_mrn": "MRN-SYNTH-A101",
        "primary_diagnosis": "Congestive Heart Failure exacerbation",
        "discharge_date": "2026-10-14",
    }, headers=coord_hdr)
    case_a = case_a_res.json()
    case_a_id = case_a["id"]
    record("CASE-01", "Create Case A (Patient A)", "HTTP 201 Created", f"HTTP {case_a_res.status_code}", case_a_res.status_code == 201)

    case_b_res = client.post("/api/v1/cases", json={
        "patient_id": "PT-BOB-02",
        "synthetic_mrn": "MRN-SYNTH-B202",
        "primary_diagnosis": "Total Knee Arthroplasty recovery",
        "discharge_date": "2026-10-18",
    }, headers=coord_hdr)
    case_b = case_b_res.json()
    case_b_id = case_b["id"]
    record("CASE-02", "Create Case B (Patient B)", "HTTP 201 Created", f"HTTP {case_b_res.status_code}", case_b_res.status_code == 201)

    # Patient Isolation: Patient A reading Case A vs Case B
    p_a_read_a = client.get(f"/api/v1/cases/{case_a_id}", headers=patient_a_hdr)
    record("ISOLATION-01", "Patient A accessing Case A", "HTTP 200 OK", f"HTTP {p_a_read_a.status_code}", p_a_read_a.status_code == 200)

    p_a_read_b = client.get(f"/api/v1/cases/{case_b_id}", headers=patient_a_hdr)
    record("ISOLATION-02", "Patient A accessing Case B", "HTTP 403 Forbidden", f"HTTP {p_a_read_b.status_code}", p_a_read_b.status_code == 403)

    p_b_read_a = client.get(f"/api/v1/cases/{case_a_id}", headers=patient_b_hdr)
    record("ISOLATION-03", "Patient B accessing Case A", "HTTP 403 Forbidden", f"HTTP {p_b_read_a.status_code}", p_b_read_a.status_code == 403)

    # 3. Clinical Instructions
    inst_res = client.post(f"/api/v1/cases/{case_a_id}/instructions", json={
        "title": "Low Sodium Diet (2000mg/day)",
        "text": "Restrict daily sodium intake to under 2000mg.",
        "category": "diet",
        "source_document": "discharge_orders_cardiology.pdf",
        "evidence_text": "Sodium restriction indicated for Stage C heart failure.",
        "confidence_score": 0.99,
    }, headers=coord_hdr)
    inst = inst_res.json()
    record("INST-01", "Create Clinical Instruction", "Evidence text preserved", f"Source: {inst.get('source_document')}", inst.get("evidence_text") == "Sodium restriction indicated for Stage C heart failure.")

    # 4. Tasks & Review Safeguards
    # Task 1: Non-clinical appointment task
    t1_res = client.post(f"/api/v1/cases/{case_a_id}/tasks", json={
        "title": "Schedule 7-day Cardiology Clinic Visit",
        "category": "appointment",
        "requires_human_review": False,
    }, headers=coord_hdr)
    t1 = t1_res.json()
    t1_id = t1["id"]
    record("TASK-01", "Create Non-Clinical Task", "Status pending", f"Status: {t1.get('status')}", t1.get("status") == "pending")

    # Task 2: High-risk clinical titration task
    t2_res = client.post(f"/api/v1/cases/{case_a_id}/tasks", json={
        "title": "Titrate Beta-Blocker to 25mg BID",
        "category": "medication",
        "requires_human_review": True,
        "is_clinical": True,
    }, headers=coord_hdr)
    t2 = t2_res.json()
    t2_id = t2["id"]
    record("TASK-02", "Clinical Task Review Safeguard", "Status pending_review", f"Status: {t2.get('status')}", t2.get("status") == "pending_review")

    # Direct illegal transition attempt: Cannot complete clinical task directly without review
    illegal_res = client.patch(f"/api/v1/tasks/{t2_id}", json={"status": "completed"}, headers=coord_hdr)
    record("TASK-03", "Reject Direct Clinical Completion", "HTTP 400 Bad Request", f"HTTP {illegal_res.status_code}", illegal_res.status_code == 400)

    # 5. Human Review Workflow
    rev_create = client.post("/api/v1/reviews", json={
        "case_id": case_a_id,
        "task_id": t2_id,
        "clinical_rationale": "High risk titration requires physician review of renal function",
    }, headers=coord_hdr)
    rev_id = rev_create.json()["id"]

    # Coordinator cannot resolve review directly -> 403
    coord_res_resolve = client.post(f"/api/v1/reviews/{rev_id}/resolve", json={"decision": "approved"}, headers=coord_hdr)
    record("REVIEW-01", "Unauthorized Review Resolution", "HTTP 403 Forbidden", f"HTTP {coord_res_resolve.status_code}", coord_res_resolve.status_code == 403)

    # Reviewer approves -> 200 OK
    rev_res_resolve = client.post(f"/api/v1/reviews/{rev_id}/resolve", json={
        "decision": "approved",
        "clinical_rationale": "eGFR > 60 and resting HR 72 bpm; approved.",
        "reviewer_notes": "Confirmed titration schedule.",
    }, headers=rev_hdr)
    record("REVIEW-02", "Reviewer Approval", "Status approved", f"Status: {rev_res_resolve.json().get('status')}", rev_res_resolve.json().get("status") == "approved")

    # Verify task transitioned to in_progress
    t2_updated = client.get(f"/api/v1/tasks/{t2_id}", headers=coord_hdr).json()
    record("TASK-04", "Task Transition Post-Approval", "Status in_progress", f"Status: {t2_updated.get('status')}", t2_updated.get("status") == "in_progress")

    # 6. Voice Callback Telephony
    voice_res = client.post(f"/api/v1/tasks/{t1_id}/voice-callback", json={
        "outcome": "CONFIRMED",
        "duration_seconds": 88,
        "transcript_summary": "Patient confirmed cardiology follow-up appointment.",
    })
    v_data = voice_res.json()
    record("VOICE-01", "Voice Callback CONFIRMED", "new_task_status: completed", f"Status: {v_data.get('new_task_status')}", v_data.get("new_task_status") == "completed")

    # 7. Execution Summary
    exec_summary = client.get(f"/api/v1/cases/{case_a_id}/execution-summary", headers=coord_hdr).json()
    counts_valid = (
        exec_summary.get("total_tasks") == 2
        and exec_summary.get("completed") == 1
        and len(exec_summary.get("appointment_history", [])) == 1
        and len(exec_summary.get("reminder_call_outcomes", [])) == 1
        and len(exec_summary.get("reviewer_resolutions", [])) == 1
    )
    record("SUMMARY-01", "Execution Summary Verification", "Underlying Firestore counts match exactly", f"Total: {exec_summary.get('total_tasks')}, Completed: {exec_summary.get('completed')}", counts_valid)

    # 8. Provider Directory & Matching
    client.post("/api/v1/providers", json={"name": "Dr. Elena Vance, MD", "specialty": "Cardiology", "zip_code": "22030", "in_network": True, "rating": 4.95}, headers=coord_hdr)
    client.post("/api/v1/providers", json={"name": "Apex Mobility PT", "specialty": "Physiotherapy", "zip_code": "22030", "in_network": True, "rating": 4.8}, headers=coord_hdr)
    client.post("/api/v1/providers", json={"name": "Metro Health Clinic", "specialty": "General Medicine", "zip_code": "22030", "in_network": True, "rating": 4.7}, headers=coord_hdr)
    client.post("/api/v1/providers", json={"name": "Horizon Restorative Center", "specialty": "Rehabilitation", "zip_code": "22030", "in_network": True, "rating": 4.85}, headers=coord_hdr)

    match_res = client.get("/api/v1/providers/match/suggest?specialty=Cardiology&zip_code=22030", headers=coord_hdr)
    match_data = match_res.json()
    record("PROVIDER-01", "Provider Matching Suggestion", "Matched Dr. Elena Vance, MD", f"Matched: {match_data.get('name')}", match_data.get("name") == "Dr. Elena Vance, MD")

    # 9. Knowledge / CareBridge Wiki
    know_res = client.post("/api/v1/knowledge", json={
        "title": "Heart Failure Warning Signs Protocol",
        "category": "warning_signs",
        "description": "Shortness of breath at rest, bilateral ankle edema, or weight gain > 3 lbs.",
        "linked_medication_ids": ["med-lasix-01"],
        "linked_warning_sign_ids": ["warn-edema-01", "warn-dyspnea-01"],
    }, headers=coord_hdr)
    know_id = know_res.json()["id"]
    get_know = client.get(f"/api/v1/knowledge/{know_id}", headers=coord_hdr).json()
    record("KNOWLEDGE-01", "CareBridge Wiki Document Linkage", "Linked references intact without Neo4j", f"Linked meds: {get_know.get('linked_medication_ids')}", "med-lasix-01" in get_know.get("linked_medication_ids", []))

    # 10. Audit Trail & Immutability
    audit_trail = client.get(f"/api/v1/audit?case_id={case_a_id}", headers=coord_hdr).json()
    record("AUDIT-01", "Audit Event Logging", "Multiple append-only audit events logged", f"Count: {len(audit_trail)}", len(audit_trail) >= 4)

    audit_del = client.delete("/api/v1/audit", headers=admin_hdr)
    record("AUDIT-02", "Audit Immutability (Delete blocked)", "HTTP 405 Method Not Allowed", f"HTTP {audit_del.status_code}", audit_del.status_code == 405)

    # 11. Safety Failure Tests
    bad_case = client.get("/api/v1/cases/random-missing-uuid", headers=coord_hdr)
    record("SAFETY-01", "Non-existent Case Access", "HTTP 404 Not Found", f"HTTP {bad_case.status_code}", bad_case.status_code == 404)

    bad_task = client.get("/api/v1/tasks/random-missing-task", headers=coord_hdr)
    record("SAFETY-02", "Non-existent Task Access", "HTTP 404 Not Found", f"HTTP {bad_task.status_code}", bad_task.status_code == 404)

    all_passed = all(r["status"] == "PASS" for r in results)
    print("\n" + "="*60)
    print(f"ACCEPTANCE SUITE SUMMARY: {len(results)} tests executed. All Passed: {all_passed}")
    print("="*60)
    return results

if __name__ == "__main__":
    run_acceptance_suite()
