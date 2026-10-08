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
                      |   - Coordinator / Clinician Portal    |
                      |   - Human-in-the-Loop Review UI       |
                      +-------------------+-------------------+
                                          |
                        HTTP REST / JSON  |   Realtime Subscriptions
                                          |   (Firestore Client)
                                          v             ^
+-----------------------------------------+----+        |
|          FastAPI Backend Core (Member 1)     |        |
|  - REST Endpoints (/cases, /tasks, /reviews) |        |
|  - LangGraph Orchestrator & State Machine    |        |
|  - RBAC & Minimum-Necessary Audit Logging   |        |
|  - Execution Summary Aggregator             |        |
+---------+--------------------+---------------+        |
          |                    |                        |
          v                    v                        |
+-------------------+  +-----------------------+        |
|  PostgreSQL DB    |  | Extraction & AI Engine|        |
|  (Single Source   |  | (Member 2)            |        |
|   of Truth)       |  | - Structured NER      |        |
+-------------------+  | - Safety Classifiers  |        |
                       | - Patient Rewriter    |        |
                       +-----------+-----------+        |
                                   |                    |
                                   v                    |
                       +-----------------------+        |
                       | Realtime Projections  |--------+
                       | & Integrations        |
                       | (Member 4)            |
                       | - Firestore Projector |
                       | - Provider Matching   |
                       | - Voice Callbacks     |
                       +-----------------------+
```

### Key Principles
1. **Single Source of Truth**: PostgreSQL stores all definitive records, state transitions, and audit logs.
2. **Realtime Projections**: Firebase Firestore projects updates for live dashboards without being the primary write store.
3. **Zero Autonomous Clinical Action**: Every clinical recommendation, dosage adjustment, or referral requires explicit human-in-the-loop sign-off before execution.
4. **Synthetic Data Only**: Strictly artificial patient and provider records (e.g. synthetic MRNs, generated clinical vignettes).
5. **No Over-Engineering**: 24-hour hackathon prototype: single Docker service (PostgreSQL), modular monolithic backend, fast lightweight deployment.

---

## 2. Team Ownership & Responsibilities

| Team Member | Domain & Ownership | Key Files & Modules |
| :--- | :--- | :--- |
| **Member 1** | **FastAPI Core & Orchestration**<br>• Core REST APIs (cases, tasks, reviews, execution summary)<br>• PostgreSQL schema & migrations<br>• LangGraph agent orchestration & task state machine<br>• RBAC & audit logging | `backend/app/main.py`<br>`backend/app/api/cases.py`<br>`backend/app/api/tasks.py`<br>`backend/app/api/reviews.py`<br>`backend/app/api/execution_summary.py`<br>`backend/app/orchestration/*`<br>`backend/app/security/*`<br>`backend/app/db/*` |
| **Member 2** | **Document Extraction & Clinical AI Engine**<br>• Discharge summary text extraction<br>• LLM structured extraction (JSON schema)<br>• Recommendation engine & safety classification<br>• Patient-friendly instruction rewriting<br>• Clinical integrity checks | `backend/app/services/extraction_service.py`<br>`backend/app/services/recommendation_service.py`<br>`backend/app/orchestration/graph.py` |
| **Member 3** | **Next.js Frontend & Dashboards**<br>• Patient dashboard & care plan<br>• Admin / coordinator dashboard<br>• Clinical review UI (one-click approve/modify/reject)<br>• Discharge timeline UI | `frontend/` (Next.js, TypeScript, React) |
| **Member 4** | **Realtime, Integrations & Datasets**<br>• Firestore realtime projection service<br>• Provider matching & synthetic healthcare datasets<br>• Patient knowledge graph / wiki schema<br>• Telephony voice callback webhook integration<br>• Security, privacy, and end-to-end integration tests | `backend/app/integrations/firestore.py`<br>`backend/app/integrations/voice_callback.py`<br>`backend/app/api/voice_callback.py`<br>`backend/app/api/providers.py`<br>`backend/app/services/provider_service.py`<br>`backend/tests/` |

---

## 3. Project Structure

```
acentra-final/
├── .env.example                # Environment variables template
├── .gitignore                  # Git ignore rules
├── docker-compose.yml          # PostgreSQL single service
├── README.md                   # System documentation
├── backend/
│   ├── requirements.txt        # Backend dependencies
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py           # Settings & environment parser
│   │   ├── main.py             # FastAPI entrypoint & lifespan
│   │   ├── api/                # API route handlers
│   │   │   ├── health.py       # GET /health
│   │   │   ├── cases.py        # /api/v1/cases
│   │   │   ├── tasks.py        # /api/v1/tasks
│   │   │   ├── reviews.py      # /api/v1/reviews (Human-in-the-loop)
│   │   │   ├── providers.py    # /api/v1/providers
│   │   │   ├── audit.py        # /api/v1/audit
│   │   │   ├── execution_summary.py # /api/v1/execution-summary
│   │   │   ├── voice_callback.py    # /api/v1/voice-callback
│   │   │   └── router.py       # Aggregated API router
│   │   ├── models/             # SQLAlchemy ORM models
│   │   │   ├── base.py
│   │   │   ├── case.py
│   │   │   ├── task.py
│   │   │   ├── review.py
│   │   │   ├── provider.py
│   │   │   └── audit.py
│   │   ├── schemas/            # Pydantic validation schemas
│   │   │   ├── common.py
│   │   │   ├── case.py
│   │   │   ├── task.py
│   │   │   ├── review.py
│   │   │   ├── provider.py
│   │   │   ├── audit.py
│   │   │   ├── execution_summary.py
│   │   │   └── voice_callback.py
│   │   ├── services/           # Service & business logic layer
│   │   │   ├── case_service.py
│   │   │   ├── task_service.py
│   │   │   ├── review_service.py
│   │   │   ├── provider_service.py
│   │   │   ├── audit_service.py
│   │   │   └── execution_summary_service.py
│   │   ├── orchestration/      # LangGraph & state machine coordinator
│   │   │   ├── state_machine.py
│   │   │   └── graph.py
│   │   ├── security/           # JWT, RBAC & audit helpers
│   │   │   ├── rbac.py
│   │   │   ├── auth.py
│   │   │   └── audit_context.py
│   │   ├── db/                 # Database engine & session
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   └── integrations/       # External service adapters
│   │       ├── firestore.py
│   │       └── voice_callback.py
│   └── tests/                  # Pytest test suite
│       ├── conftest.py
│       ├── test_health.py
│       └── test_scaffold.py
└── frontend/                   # Member 3 UI space
    └── README.md
```

---

## 4. Local Setup & Running

### Prerequisites
- Python 3.11+
- Docker & Docker Compose (for PostgreSQL)
- Node.js 20+ (for Frontend)

### Step 1: Clone & Configure Environment
```bash
cp .env.example .env
```

### Step 2: Start PostgreSQL Database
```bash
docker compose up -d
```
Verify PostgreSQL is ready:
```bash
docker compose ps
```

### Step 3: Install Backend Dependencies & Start FastAPI
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

# Install requirements
pip install -r backend/requirements.txt

# Run backend with live reload
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will be available at:
- **API Root**: `http://localhost:8000/`
- **Health Check**: `http://localhost:8000/health`
- **Swagger Documentation**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### Step 4: Run Tests
```bash
pytest backend/tests -v
```

---

## 5. Environment Variables Reference

| Variable | Description | Default Value | Required For |
| :--- | :--- | :--- | :--- |
| `ENVIRONMENT` | Environment name | `development` | Core |
| `DEBUG` | FastAPI debug mode | `True` | Core |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:postgres@localhost:5432/carebridge_db` | Core DB |
| `CORS_ORIGINS` | Comma-separated allowed CORS origins | `http://localhost:3000,http://127.0.0.1:3000` | Frontend Integration |
| `SECRET_KEY` | JWT signing secret | `carebridge-hackathon-development-secret-key...` | Security |
| `OPENAI_API_KEY` | LLM API key for extraction | `""` (empty for scaffold) | Member 2 (AI Engine) |
| `FIREBASE_PROJECT_ID` | Firestore Project ID | `""` (empty for scaffold) | Member 4 (Realtime) |
| `VOICE_CALLBACK_API_KEY`| Telephony provider key | `""` (empty for scaffold) | Member 4 (Voice) |

---

## 6. API Conventions & Guardrails

1. **Base URL Prefix**: All resource endpoints are scoped to `/api/v1`.
2. **Health Check**: Available at both `/health` and `/api/v1/health`.
3. **HTTP Status Codes**:
   - `200 OK`: Successful read/update
   - `201 Created`: Resource created
   - `400 Bad Request`: Validation failure
   - `403 Forbidden`: Role permission denied
   - `404 Not Found`: Resource does not exist
4. **Role Headers for Rapid Local Testing**:
   - Pass header `x-user-role: clinician` or `coordinator` or `admin` or `patient`
   - Pass header `x-user-id: <user_id>`
5. **Human-in-the-Loop Mandate**:
   - Every clinical task has `requires_human_review=True` by default.
   - Tasks cannot transition to completed status without an explicit approval recorded via `POST /api/v1/reviews/{id}/decision`.
