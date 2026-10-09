# CareBridge

**Agentic Hospital Discharge & Follow-up Coordinator**  
*Turning complex hospital discharge summaries into evidence-linked, trackable, and safe follow-up care plans.*

---

**Track:** Acentra Health Build to Care Hackathon | **Team:** Goodfellas  
**Core Principle:** *AI recommends. Rules protect. Humans decide. The system remembers.*

---

## Overview

Patients transitioning from hospital to home often struggle with complex, jargon-heavy discharge summaries, leading to missed medications, unbooked follow-up tests, and avoidable readmissions. While standard LLMs can summarize text, they frequently hallucinate dates, miss critical dosages, or generate unverified advice.

**CareBridge** solves this with an **evidence-gated architecture**: it extracts structured post-discharge instructions, deterministically verifies each against source document text, routes ambiguous or clinically sensitive items to hospital clinicians, and publishes verified, schedule-driven care tasks to a patient portal in English, Tamil, and Hindi.

CareBridge acts as an **organizer and explanatory bridge**, not a prescriber:
- **Never diagnoses** or recommends new clinical treatments.
- **Never activates** an unverified or sensitive instruction without human approval.
- **Anchors every task** to its exact verbatim quote and page span in the original document.

---

## The Evidence-Gated Pipeline

```mermaid
flowchart LR
    Doc["Discharge Summary<br/>(.pdf / .txt)"] --> Ingest["Ingestion & SHA-256"]
    Ingest --> Extract["Gemini 2.0 Flash<br/>(LangGraph)"]
    Extract --> Validate["Pydantic v2<br/>Schema Validation"]
    Validate --> Evidence["Verbatim Evidence<br/>Span Verification"]
    Evidence --> Gate["Deterministic<br/>Safety Gate"]

    Gate -- "Flagged / Ambiguous" --> Review["Hospital Review Queue<br/>(Clinician Decision)"]
    Review -- "Approve" --> Task["Task Coordinator<br/>& Plain Language"]
    Review -- "Reject" --> Drop["Withheld / Cancelled"]
    Gate -- "Safe" --> Task

    Task --> Portal["Patient Portal<br/>(Checklist, Calendar, Chat)"]
    Task --> Audit["MySQL Audit Trail<br/>(Append-Only)"]
```

### The 7-Stage Guarantee Ladder

1. **Extraction Proposes:** Google Gemini 2.0 Flash (via LangGraph) extracts candidate instructions across medications, appointments, tests, wound care, and warning signs. Unstated values remain `NULL`.
2. **Schema Validates:** Pydantic v2 schemas reject invalid data and placeholder values (`"unknown"`, `"as advised"`).
3. **Evidence Verifies:** Character-span matching validates that cited quotes exist verbatim in the uploaded document.
4. **Deterministic Gate Evaluates:** Python rules (no LLM) inspect high-risk medications (insulin, warfarin, opioids), contradictory orders, vague timing, and structural headings.
5. **Human Clinician Decides:** Flagged or sensitive instructions enter the **Hospital Review Queue**. Only hospital clinicians can edit, approve, or reject them.
6. **Controlled Activation:** Tasks only become visible to patients when `is_active = True`, requiring gate clearance or clinician approval.
7. **Append-Only Audit:** Every extraction, review decision, task completion, and chat escalation is immutably logged in MySQL.

---

## Key Features

| Domain | Key Capabilities |
|---|---|
| **Document Intelligence** | Digital PDF (`.pdf`) and text (`.txt`) ingestion, SHA-256 deduplication, verbatim evidence citation with document page and character offsets, automatic structural heading suppression. |
| **Clinical Safety Gate** | Interception of narrow-therapeutic-index drugs, contradiction detection, relative date resolution ladder (anchored to stated discharge dates), and reviewer audit tracking. |
| **Patient Coordination** | Daily time-slotted task checklist (morning, afternoon, evening, night), 120-day interactive care calendar, and persistent emergency warning signs banner. |
| **Multilingual Support** | Plain-language care instructions in **English**, **Tamil (தமிழ்)**, and **Hindi (हिन्दी)** with clinical drug names and dosages preserved verbatim. |
| **Grounded Assistant** | Patient chat assistant strictly grounded on the patient's approved MySQL plan; refuses symptom diagnosis, blocks prompt injections, and escalates clinical queries to the hospital team. |
| **Enterprise Security** | Role-Based Access Control (`PATIENT`, `HOSPITAL_AUTHORITY`, `ADMIN`), hospital tenant isolation, HTTP-only JWT cookies, CSRF protection, and append-only audit logging. |

---

## Technology Stack

| Component | Technology | Implementation Role |
|---|---|---|
| **Frontend** | Next.js 15.5, React 19, TypeScript, Tailwind CSS | App Router, clinical coordinator & patient portal interfaces |
| **Backend API** | FastAPI 0.115, Python 3.12+, Pydantic v2.10 | REST API, role-based dependencies, CSRF & security middleware |
| **AI Orchestration** | LangGraph 0.2.60, Google Gemini 2.0 Flash | State-graph extraction (`google-genai` SDK); offline regex fallback |
| **Database & ORM** | MySQL 8.0, SQLAlchemy 2.0, Alembic 1.14 | InnoDB engine, 26 relational tables, strict foreign keys, migrations |
| **Security & Auth** | Argon2id, PyJWT, Python-Multipart | Memory-hard password hashing, token rotation, rate limiting |
| **Document Parsing** | PyPDF 5.1 | Text-layer extraction from digital medical discharge PDFs |

---

## Quickstart & Installation

### Prerequisites
- Python 3.12+, Node.js 18.18+, and MySQL 8.0+

### 1. Database Setup
```sql
CREATE DATABASE carebridge CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE carebridge_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'carebridge_user'@'127.0.0.1' IDENTIFIED BY 'CareBridgeDev#2026';
GRANT ALL PRIVILEGES ON carebridge.* TO 'carebridge_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON carebridge_test.* TO 'carebridge_user'@'127.0.0.1';
FLUSH PRIVILEGES;
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS) or .venv\Scripts\Activate.ps1 (Windows)
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env: set DATABASE_URL, JWT_SECRET, and GEMINI_API_KEY (or EXTRACTION_ENGINE=heuristic for offline mode)
alembic upgrade head
```

### 3. Seed Synthetic Demo Data & Run
```bash
# Seed 3 synthetic cases (Cardiology, Orthopedic, Ambiguous) from repository root:
python scripts/seed_demo_data.py --run-pipeline

# Terminal 1 — Start Backend API (:8000)
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2 — Start Frontend App (:3000)
cd frontend && npm install && npm run dev
```

- Web App: `http://localhost:3000` | Swagger API Docs: `http://localhost:8000/docs`

---

## Demo Walkthrough & Credentials

All demo accounts use password: `CareBridge#2026` *(development only)*

| Email | Role | Scenario |
|---|---|---|
| `authority@carebridge.local` | `HOSPITAL_AUTHORITY` | Full coordinator access across Meridian General & Riverside Community |
| `authority.mgh@carebridge.local` | `HOSPITAL_AUTHORITY` | Scoped coordinator access to Meridian General Hospital only |
| `patient.anandhi@carebridge.local` | `PATIENT` | Cardiology case (Tamil preference) with daily medication schedule |
| `patient.karthik@carebridge.local` | `PATIENT` | Orthopedic case (English preference) with therapy & suture removal tasks |
| `patient.meena@carebridge.local` | `PATIENT` | Ambiguous case (Hindi preference) showing items intercepted in review |
| `admin@carebridge.local` | `ADMIN` | System administrator with full access to audit logs and directories |

### Recommended 6-Step Evaluation Flow
1. **Hospital Login:** Sign in as `authority@carebridge.local`. Inspect dashboard, cases, and review counts.
2. **Upload & Pipeline:** Open a case, upload `backend/tests/fixtures/cardiology_summary.txt`, and click **Run Pipeline**.
3. **Evidence Inspection:** Inspect extracted instructions and click through to verify character-offset source quotes.
4. **Clinical Review:** Navigate to `/hospital/reviews` to review, edit, and approve ambiguous instructions.
5. **Patient Portal:** Log in as `patient.anandhi@carebridge.local` to view the emergency banner, today's checklist, care timeline, and plain-language translations.
6. **Grounded Assistant & Audit:** Ask the assistant about morning medications and observe clinical refusal on dosage changes. Log in as `admin@carebridge.local` to review the immutable audit trail.

---

## Testing & Verification

```bash
# 1. Run all 203 automated backend tests (requires MySQL carebridge_test):
cd backend && python -m pytest tests/ -q

# 2. Frontend typecheck & production build:
cd frontend && npm run typecheck && npm run build

# 3. Live 71-step end-to-end acceptance demo (with backend running):
python scripts/acceptance_demo.py
```

### Verified Test Matrix (203 Pytest Tests)

| Test Suite | Tests | Scope |
|---|---|---|
| `test_safety_gate.py` | 69 | Gate rules: high-risk drugs, ambiguities, date ladder, structural headings, evidence quotes |
| `test_tasks_and_reviews.py` | 30 | Recurrence scheduling, human review decisions, task activation, duplicate completion locks |
| `test_assistant.py` | 27 | Plan grounding, citation verification, clinical refusals, emergency detection, injection defense |
| `test_providers_and_ingestion.py` | 19 | Document hashing, upload validation, keyword directory matching, non-booking disclaimer |
| `test_auth.py` | 18 | Argon2id verification, JWT issuance/expiry, refresh token rotation, lockout counters, CSRF |
| `test_isolation.py` | 16 | Cross-patient isolation, cross-hospital scope boundaries, unauthorized endpoint protection |
| `test_pipeline.py` | 14 | LangGraph state transitions, document persistence, idempotency key verification |
| `test_patient_creation.py` | 10 | Synthetic MRN generation, portal user provisioning, hospital membership scoping |

---

## Limitations & Future Roadmap

- **Current Limitations:** Ingests text-layer PDFs and text files (no OCR for image-only scans); synchronous HTTP pipeline execution; keyword-based provider matching; in-process rate limiting; outbound SMS/voice notification stubs (truthfully recorded as `UNSUPPORTED` when gateways are unset).
- **Roadmap:** Asynchronous Celery/Redis job queues, OCR integration (Google Cloud Document AI), bidirectional SMART-on-FHIR EHR connectivity, and automated IVR voice outreach in regional languages.

---

## Acknowledgments

Developed by **Team Goodfellas** for the **Acentra Health Build to Care Hackathon**.
