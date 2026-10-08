import os
import sys
from datetime import datetime, timezone

# Add parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.app.integrations.firebase import get_db

def reset_firestore():
    db = get_db()
    if not db:
        print("[Error] Firebase Admin SDK is not initialized or db connection is unavailable.")
        return

    collections_to_clean = ["tasks", "Summary", "cases", "providers", "reviews", "audit_logs", "users"]

    print("=== Clearing Old Firestore Collections ===")
    for coll_name in collections_to_clean:
        try:
            docs = db.collection(coll_name).stream()
            count = 0
            batch = db.batch()
            for doc in docs:
                batch.delete(doc.reference)
                count += 1
                if count % 400 == 0:
                    batch.commit()
                    batch = db.batch()
            batch.commit()
            print(f"Cleared {count} documents from '{coll_name}'.")
        except Exception as e:
            print(f"Warning clearing '{coll_name}': {e}")

    print("\n=== Seeding Fresh Clean Firestore Schemas ===")
    now_iso = datetime.now(timezone.utc).isoformat()

    # 1. Summary/Patient schema
    summary_doc = {
        "Summary": (
            "DISCHARGE SUMMARY & CLINICAL INSTRUCTIONS\n"
            "Patient Name: Rajesh Kumar | DOB: 14/05/1974 | MRN: SYN-PAT-001\n"
            "Admit Date: 04 Oct 2026 | Discharge Date: 08 Oct 2026\n"
            "Primary Diagnosis: Acute Coronary Syndrome (STEMI) s/p PCI to LAD with Drug-Eluting Stent.\n\n"
            "DISCHARGE MEDICATIONS & SCHEDULE:\n"
            "1. Tab. Aspirin 90 mg OD post breakfast (Continue 12 months).\n"
            "2. Tab. Ticagrelor 90 mg BID after meals (Continue 12 months).\n"
            "3. Tab. Atorvastatin 80 mg HS post dinner.\n"
            "4. Tab. Metoprolol Succinate ER 25 mg OD bedtime.\n\n"
            "FOLLOW-UP APPOINTMENTS & LABS:\n"
            "- Outpatient Cardiology Consultation with Dr. S. Ranganathan in Cardiology OPD Room 302 on 20 October 2026 at 10:30 AM.\n"
            "- Fasting Blood Glucose and Lipid Profile lab draw on 15 October 2026 at 08:00 AM.\n"
            "- Groin puncture access site inspection and sterile gauze change every 48 hours.\n\n"
            "EMERGENCY WARNING SIGNS:\n"
            "- Recurrent chest pain, heaviness, or radiation to left arm/jaw.\n"
            "- Sudden onset shortness of breath or resting dyspnea.\n"
            "- Active bleeding or hematoma at femoral access site.\n"
            "- High fever (> 100.4°F) or wound redness."
        ),
        "updated_at": now_iso
    }
    db.collection("Summary").document("Patient").set(summary_doc)
    print("Created schema document 'Summary/Patient'.")

    # 2. Users schema
    db.collection("users").document("USR-1001").set({
        "user_id": "USR-1001",
        "name": "Rajesh Kumar",
        "email": "rajesh.kumar@example.com",
        "role": "PATIENT",
        "created_at": now_iso
    })
    db.collection("users").document("USR-2001").set({
        "user_id": "USR-2001",
        "name": "Dr. A. Sharma",
        "email": "coordinator@apollo.com",
        "role": "COORDINATOR",
        "created_at": now_iso
    })
    print("Created schema documents in 'users'.")

    # 3. Cases schema
    db.collection("cases").document("CASE-1001").set({
        "case_id": "CASE-1001",
        "patient_id": "USR-1001",
        "coordinator_id": "USR-2001",
        "document_id": "DOC-1001",
        "language": "en",
        "completed_task_count": 0,
        "pending_task_count": 8,
        "blocked_instruction_count": 0,
        "created_at": now_iso,
        "last_extracted_at": now_iso
    })
    print("Created schema document 'cases/CASE-1001'.")

    # 4. Initial sample care tasks in tasks collection
    sample_tasks = [
        {
            "id": "task-gen-1-med1",
            "case_id": "CASE-1001",
            "patient_id": "SYN-PAT-001",
            "title": "Tab. Aspirin 90 mg OD post breakfast",
            "description": "Tab. Aspirin 90 mg OD post breakfast (Continue 12 months).",
            "type": "MEDICATION",
            "category": "MEDICATION",
            "status": "PENDING",
            "due_date": "2026-10-15",
            "date": "2026-10-15",
            "time": "08:30 AM",
            "timeOfDay": "Morning",
            "priority": "HIGH",
            "location": "Home",
            "doctorName": "Dr. S. Ranganathan",
            "created_at": now_iso,
            "evidence": {
                "document_id": "Summary/Patient",
                "page": 1,
                "source_text": "Tab. Aspirin 90 mg OD post breakfast (Continue 12 months).",
                "section": "MEDICATION"
            }
        },
        {
            "id": "task-gen-2-med2",
            "case_id": "CASE-1001",
            "patient_id": "SYN-PAT-001",
            "title": "Tab. Ticagrelor 90 mg BID after meals",
            "description": "Tab. Ticagrelor 90 mg BID after meals (Continue 12 months).",
            "type": "MEDICATION",
            "category": "MEDICATION",
            "status": "PENDING",
            "due_date": "2026-10-15",
            "date": "2026-10-15",
            "time": "09:00 AM",
            "timeOfDay": "Morning",
            "priority": "HIGH",
            "location": "Home",
            "doctorName": "Dr. S. Ranganathan",
            "created_at": now_iso,
            "evidence": {
                "document_id": "Summary/Patient",
                "page": 1,
                "source_text": "Tab. Ticagrelor 90 mg BID after meals (Continue 12 months).",
                "section": "MEDICATION"
            }
        },
        {
            "id": "task-gen-3-app1",
            "case_id": "CASE-1001",
            "patient_id": "SYN-PAT-001",
            "title": "Outpatient Cardiology Consultation with Dr. S. Ranganathan",
            "description": "Cardiology OPD Room 302 on 20 October 2026 at 10:30 AM.",
            "type": "APPOINTMENT",
            "category": "APPOINTMENT",
            "status": "PENDING",
            "due_date": "2026-10-20",
            "date": "2026-10-20",
            "time": "10:30 AM",
            "timeOfDay": "Morning",
            "priority": "MEDIUM",
            "location": "Cardiology OPD Room 302",
            "doctorName": "Dr. S. Ranganathan",
            "created_at": now_iso,
            "evidence": {
                "document_id": "Summary/Patient",
                "page": 1,
                "source_text": "Outpatient Cardiology Consultation with Dr. S. Ranganathan in Cardiology OPD Room 302 on 20 October 2026 at 10:30 AM.",
                "section": "APPOINTMENT"
            }
        }
    ]

    for t in sample_tasks:
        db.collection("tasks").document(t["id"]).set(t)
    print("Created fresh clean documents in 'tasks'.")

    print("\n✅ Firestore Database reset & schema initialization completed successfully!")

if __name__ == "__main__":
    reset_firestore()
