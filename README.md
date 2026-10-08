# CareBridge

> **Agentic Hospital Discharge & Follow-up Coordinator**  
> *Acentra Health Build to Care Hackathon Prototype*

---

## 1. System Architecture

CareBridge coordinates patient transitions from acute hospital discharge through 30-day post-discharge recovery. It combines agentic coordination with strict human-in-the-loop clinical governance.

```
                      +---------------------------------------+
                      |   Next.js Frontend (Member 3)         |
                      |   - Patient Recovery Dashboard        |
                      |   - Coordinator / Reviewer Portal     |
                      |   - Human-in-the-Loop Review UI       |
                      |   - Realtime Listeners (Firebase SDK) |
                      +-------------------+-------------------+
                                          |
                        HTTP REST / JSON  |   Realtime Subscriptions
                                          |   (Firebase Web SDK)
                                          v             ^
+-----------------------------------------+----+        |
|          FastAPI Backend Core (Member 1)     |        |
|  - REST Endpoints (/cases, /tasks, /reviews) |        |
|  - LangGraph Orchestrator & State Machine    |        |
|  - Firebase Admin SDK Token Verification     |        |
|  - Append-Only Audit Logging                 |        |
|  - Execution Summary Aggregator             |        |
+---------------------+------------------------+        |
                      |                                 |
                      | Privileged Writes / Updates     |
                      v                                 |
+----------------------------------------------+        |
|      Firebase Firestore (CANONICAL DB)       |--------+
|  - Single source of truth for all entities   |
|  - Realtime updates projected to clients     |
+---------------------+------------------------+
                      |
                      v
+----------------------------------------------+
| AI Extraction & Recommendation (Member 2)    |
| Telephony & Voice Callbacks (Member 4)       |
| Offline Analytics Scaffolding (PostgreSQL)   |
+----------------------------------------------+
```

### Key Principles
1. **Firebase Firestore as Canonical Operational Database**: Firestore is the single source of truth for cases, patients, instructions, tasks, reviews, execution history, provider matching, and audit events.
2. **PostgreSQL strictly for offline analytics**: PostgreSQL is preserved solely for future relational analytics/archival scaffolding and is NOT in the operational runtime path.
3. **Zero Autonomous Clinical Action**: Every clinical recommendation or sensitive item requires explicit human review (`REVIEWER` or `ADMIN`) before execution.
4. **Synthetic Data Only**: Strictly artificial patient and provider records (e.g. synthetic MRNs, generated clinical vignettes).
5. **No Over-Engineering**: 24-hour hackathon prototype: single Docker service for analytics (PostgreSQL), zero-dependency mock mode for local dev without credentials, modular monolithic backend.

---

## 2. Firestore Data Model

- `patients/{patientId}` — Synthetic patient demographic and recovery profile
- `users/{uid}` — User accounts with custom claims (`role`, `patient_id`)
- `cases/{caseId}` — Hospital discharge coordination cases
  - `instructions/{instructionId}` — Extracted clinical discharge instructions
  - `tasks/{taskId}` — Actionable follow-up tasks (`requires_human_review`, status)
  - `reviews/{reviewId}` — Human-in-the-loop review queue and clinical decisions
  - `execution/{eventId}` — Chronological execution history (voice callbacks, reminders, review decisions)
  - `audit/{eventId}` — Append-only audit trail
- `providers/{providerId}` — Healthcare provider directory and network matching
- `knowledge/{knowledgeId}` — Clinical context, warning signs, medication rules (linked via document IDs, no Neo4j)

---

## 3. Team Ownership & Responsibilities

| Team Member | Domain & Ownership | Key Files & Modules |
| :--- | :--- | :--- |
| **Member 1** | **FastAPI Core & Orchestration**<br>• Core REST APIs (cases, tasks, reviews, execution summary)<br>• Firestore canonical state persistence<br>• LangGraph agent orchestration & task state machine<br>• Firebase Auth & append-only audit logging | `backend/app/main.py`<br>`backend/app/api/cases.py`<br>`backend/app/api/tasks.py`<br>`backend/app/api/reviews.py`<br>`backend/app/api/execution_summary.py`<br>`backend/app/orchestration/*`<br>`backend/app/security/*`<br>`backend/app/integrations/firebase.py` |
| **Member 2** | **Document Extraction & Clinical AI Engine**<br>• Discharge summary text extraction<br>• LLM structured extraction (JSON schema)<br>• Recommendation engine & safety classification<br>• Patient-friendly instruction rewriting<br>• Clinical integrity checks | `backend/app/services/extraction_service.py`<br>`backend/app/services/recommendation_service.py`<br>`backend/app/orchestration/graph.py` |
| **Member 3** | **Next.js Frontend & Dashboards**<br>• Patient dashboard & care plan<br>• Admin / coordinator dashboard<br>• Clinical review UI (one-click approve/modify/reject)<br>• Discharge timeline UI with Firebase Web SDK listeners | `frontend/` (Next.js, TypeScript, React) |
| **Member 4** | **Realtime, Integrations & Datasets**<br>• Firestore realtime schema & projection<br>• Provider matching & synthetic healthcare datasets<br>• Knowledge graph/wiki schema via document links<br>• Telephony voice callback webhook integration<br>• Security rules (`firestore.rules`) and integration tests | `backend/app/integrations/firebase.py`<br>`backend/app/api/voice_callback.py`<br>`backend/app/api/providers.py`<br>`backend/app/api/knowledge.py`<br>`firestore.rules`<br>`backend/tests/` |

---

## 4. Local Setup & Running

### Prerequisites
- Python 3.11+
- Node.js 20+ (for Frontend)
- Optional: Docker (if running PostgreSQL analytics container)

### Step 1: Configure Environment
```bash
cp .env.example .env
```
*(By default, `FIREBASE_ENABLED=false` boots into local development mode with a built-in in-memory Firestore mock, requiring zero external credentials).*

### Step 2: Install Backend Dependencies & Start FastAPI
```powershell
# In PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend is available at:
- **API Root**: `http://localhost:8000/`
- **Health Check**: `http://localhost:8000/health`
- **Firebase Status**: `http://localhost:8000/api/v1/integrations/firebase/health`
- **Swagger Documentation**: `http://localhost:8000/docs`

### Step 3: Run Tests
```powershell
.\.venv\Scripts\pytest backend/tests -v
```

---

## 5. Security & Roles

Authentication is backed by **Firebase Authentication** using custom claims for roles:
- `PATIENT` — Access restricted to own patient records and tasks (patient isolation enforced)
- `COORDINATOR` — Operational care coordination, case creation, and task management
- `REVIEWER` — Clinical review authority (approve, modify, reject high-risk actions)
- `ADMIN` — System-wide management and audit review

### Security Rules
Direct client access is secured by [firestore.rules](file:///c:/Users/keshv/OneDrive/Desktop/acentra%20final/firestore.rules). Normal users cannot modify or delete append-only audit records.
