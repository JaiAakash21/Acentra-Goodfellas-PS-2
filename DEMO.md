# CareBridge: Hackathon Demo Guide

This guide outlines the ideal 9-step end-to-end demonstration of the CareBridge system using the safe, synthetic datasets provided in this repository.

## The Core Concept
Our strongest message to judges is:
> **"We use completely synthetic patient, discharge, and provider data. The discharge summary is the source of truth; AI extracts and explains it, deterministic validation checks it, evidence shows where it came from, and clinically sensitive or ambiguous information is routed to a human instead of being guessed."**

---

## The 9-Step Demo Flow

### ① Upload
Upload the synthetic discharge summary (`data/discharge_summaries/case_001.txt`).
This document explicitly contains safe but tricky edge cases (ambiguous timing, missing medication details).

### ② AI Extraction
The system identifies exactly 6 instructions from the unstructured text.

### ③ Source Evidence
Click the **"Source Evidence"** button on a generated task.
The slide-out drawer will perfectly highlight the exact verbatim text and page number where the AI extracted this information from, proving zero hallucination.

### ④ Validation & Care Plan Linter
Show the deterministic validation rules in action:
- **Cardiology (14 days)** -> Actionable & Safe
- **CBC (5 days)** -> Actionable & Safe
- **Physiotherapy (next week)** -> Needs Review (ambiguous relative timing)
- **Continue prescribed medication** -> Needs Review (incomplete instructions)
- **If dizziness worsens** -> Needs Review (clinical symptom requiring triage)

### ⑤ Human Review
The Reviewer resolves the uncertain instructions flagged by the Linter. The system refuses to automatically guess a medication dose.

### ⑥ Task Orchestration
Tasks are orchestrated onto the patient's Follow-up Timeline Journey:
- Cardiology Appointment (Pending)
- CBC Test (Pending)
- Physiotherapy (Needs Review)

### ⑦ Provider Finder
Click **"Nearby Provider"** on the Cardiology task.
The system securely queries the synthetic provider dataset (`data/providers/providers.csv`) and recommends potential matching providers (e.g., Dr. S. Ranganathan at HeartCare Clinic), while displaying a clear disclaimer that it is not a guaranteed medical endorsement.

### ⑧ Patient Dashboard
Show the simple, patient-friendly language rewrites on the main Patient Care Plan dashboard. (Optional: Toggle the language to Tamil/Hindi to show multi-lingual accessibility).

### ⑨ Patient marks task complete
The patient clicks **"Mark Done"** on the CBC test. The task transitions smoothly from `PENDING` -> `COMPLETED`, updating the entire timeline architecture.

---

*This demonstrates a robust, end-to-end responsible AI system, far beyond a simple generative chatbot.*
