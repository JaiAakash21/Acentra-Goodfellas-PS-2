# CareBridge

**Agentic Hospital Discharge & Follow-up Coordinator**

CareBridge turns a synthetic hospital discharge summary into a clear,
trackable, **evidence-linked** follow-up plan.

It organises and explains instructions that are *already in* a discharge
summary. It does not diagnose a condition, change medication, recommend
treatment, or present a provider match as a guarantee. Anything unclear,
conflicting or clinically sensitive is routed to a human reviewer at the
hospital before a patient ever sees it as a task.

All patient, provider and facility data in this project is synthetic.

---

## What it does

```
upload → extract → validate → safety gate → tasks → patient portal
                                   │
                                   └── NEEDS_REVIEW → human decision → tasks
```

1. **Ingest** a `.txt` or `.pdf` summary. Content is hashed, stored verbatim,
   and treated as untrusted input.
2. **Extract** structured instructions — medications, appointments, tests,
   referrals, wound care, rehab, diet, activity, warning signs — with an exact
   source quote for each. Anything the document does not state comes back
   `NULL`.
3. **Validate** against a Pydantic schema that actively rejects filler values
   like `"unknown"` or `"as advised"` masquerading as data.
4. **Gate** every item through deterministic Python rules — not a model — that
   check evidence, required fields, dates, conflicts, ambiguity and clinical
   sensitivity.
5. **Coordinate** validated items into tasks with a real schedule, derived only
   from frequency wording that is actually present.
6. **Rewrite** each item in plain language in English, Tamil and Hindi, keeping
   drug names, doses, units and dates verbatim and showing the original
   alongside.
7. **Match** follow-up needs to synthetic providers from MySQL, with the reason
   each one appeared, and no claim of booking or availability.

A patient sees a dashboard with a warning banner, timeline, calendar, today's
checklist and a grounded assistant. A hospital authority sees the review queue,
the evidence behind every item, and the audit trail.

---

## Non-negotiable behaviours

These are enforced in code and covered by tests, not just documented.

| Rule | Where it lives | Test |
|---|---|---|
| An LLM can never activate a clinical instruction | `agents/safety_gate.py`, `services/review_service.py` | `test_pipeline.py`, `test_tasks_and_reviews.py` |
| No invented dates, doses, frequencies or providers | `intelligence/extraction_schema.py`, `agents/date_rules.py` | `test_safety_gate.py` |
| No arbitrary fallback dates; ingestion date is never a discharge date | `agents/date_rules.py` | `test_safety_gate.py::test_relative_date_without_reference_is_unresolved` |
| Evidence is verified against the stored source, not asserted by a model | `agents/safety_gate.py::verify_evidence` | `test_safety_gate.py` |
| Structural headings never become tasks | `agents/safety_gate.py::rule_structural_heading` | `test_safety_gate.py`, `test_pipeline.py` |
| Only approved tasks are visible to a patient | `services/task_service.py` | `test_tasks_and_reviews.py` |
| Malformed or unavailable extraction creates nothing | `agents/graph.py` | `test_pipeline.py` |
| Provider matching reads MySQL only | `agents/provider_match.py` | `test_providers_and_ingestion.py` |
| The assistant never gives clinical advice | `services/assistant_service.py` | `test_assistant.py` |
| Cross-patient and cross-hospital isolation | `core/deps.py` + every service | `test_isolation.py` |
| Audit log is append-only | `services/audit_service.py` | throughout |

---

## Stack

- **Frontend** — Next.js 15, React 19, TypeScript, Tailwind CSS
- **Backend** — Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic,
  LangGraph, Google Gemini SDK
- **Database** — MySQL 8 (InnoDB), with real foreign keys, indexes and
  transactions. There is no SQLite, JSON or in-memory fallback anywhere.

---

## Setup

### 1. MySQL

CareBridge needs a MySQL 8 server. Install it natively, or point
`DATABASE_URL` at one you already run.

```bash
# Ubuntu/Debian
sudo apt-get install -y mysql-server
sudo service mysql start     # or: mysqld_safe --user=mysql &
```

Create the database and application user:

```sql
CREATE DATABASE carebridge CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'carebridge_user'@'127.0.0.1' IDENTIFIED BY 'change_me';
GRANT ALL PRIVILEGES ON carebridge.* TO 'carebridge_user'@'127.0.0.1';

-- Only needed to run the test suite:
CREATE DATABASE carebridge_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON carebridge_test.* TO 'carebridge_user'@'127.0.0.1';
FLUSH PRIVILEGES;
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

cp ../.env.example .env
# Edit .env: set DATABASE_URL and a long random JWT_SECRET.
# Generate one with:  python3 -c "import secrets; print(secrets.token_urlsafe(48))"

./.venv/bin/alembic upgrade head
```

The app validates its configuration at startup and **fails loudly** rather than
degrading: a missing `DATABASE_URL`, a non-MySQL URL, or a missing `JWT_SECRET`
stops the process with an explanation.

### 3. Seed synthetic data

```bash
cd ..                               # repo root
./backend/.venv/bin/python scripts/seed_demo_data.py --run-pipeline
```

The script is idempotent — run it twice and the second run creates nothing. It
refuses to run outside a development environment, so it cannot plant known
credentials in a real deployment.

It seeds three cases:

1. **Cardiology** — clean summary; most items pass the gate automatically.
2. **Orthopaedic/physiotherapy** — mixed; several items need review.
3. **Deliberately ambiguous** — `"continue as advised"`, `"follow up soon"`,
   a stop/continue contradiction, and no discharge date. Almost everything
   lands in the review queue. This is the case that shows the safety model
   working.

### 4. Run

```bash
# Terminal 1 — API on :8000
cd backend && ./.venv/bin/uvicorn app.main:app --reload --port 8000

# Terminal 2 — web on :3000
cd frontend && npm install && npm run dev
```

Open <http://localhost:3000>. API docs are at <http://localhost:8000/docs>.

### Demo accounts (local development only)

Password for all: `CareBridge#2026`

| Email | Role | Notes |
|---|---|---|
| `patient.anandhi@carebridge.local` | Patient | Cardiology case, prefers Tamil |
| `patient.karthik@carebridge.local` | Patient | Orthopaedic case, English |
| `patient.meena@carebridge.local` | Patient | Ambiguous case, Hindi |
| `authority@carebridge.local` | Hospital authority | Scoped to both hospitals |
| `authority.mgh@carebridge.local` | Hospital authority | One hospital only — use this to see scope enforcement |
| `admin@carebridge.local` | Admin | Reference data and audit |

These exist only when `APP_ENV=development` and `SEED_DEMO_ACCOUNTS=true`. Do
not reuse this password anywhere real.

---

## Adding a new patient and summary

Three ways, same result. Everything created is marked synthetic.

### In the UI (no code)

1. Sign in as a hospital authority.
2. **Patients → New patient.** Name and hospital are required; the `SYN-`
   identifier is generated unless you supply one. Tick *Create a portal login*
   to give them an email and password for the patient portal.
3. **Cases → New synthetic case**, and pick the patient you just created.
4. Open the case, **upload** the `.txt` or `.pdf` discharge summary.
5. **Run pipeline.** Watch the stages, then review the extracted instructions.
6. Clear anything in **Review queue**. Only approved items reach the patient.
7. Sign in as the patient to see the plan.

### Over the API

```bash
API=http://localhost:8000/api/v1
TOKEN=$(curl -s -X POST $API/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"authority@carebridge.local","password":"CareBridge#2026"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
AUTH="Authorization: Bearer $TOKEN"

# 1. Patient (hospital_id 1 = Meridian General in the seed data)
curl -s -X POST $API/patients -H "$AUTH" -H 'Content-Type: application/json' -d '{
  "hospital_id": 1,
  "full_name": "Ravi Kumar (synthetic)",
  "preferred_language": "ta",
  "city": "Chennai",
  "login_email": "ravi@carebridge.local",
  "login_password": "Monsoon#Harbour91"
}'

# 2. Case  → note the returned "id"
curl -s -X POST $API/cases -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"patient_id": 4, "hospital_id": 1, "department": "Cardiology"}'

# 3. Upload the summary
curl -s -X POST $API/cases/5/documents -H "$AUTH" \
  -F 'file=@/path/to/discharge_summary.txt'

# 4. Run the pipeline
curl -s -X POST $API/cases/5/pipeline-runs -H "$AUTH" \
  -H 'Content-Type: application/json' -d '{}'
```

### As another seeded case

Add a `.txt` fixture to `backend/tests/fixtures/`, add an entry to the
`PATIENTS` list in `scripts/seed_demo_data.py`, and re-run the seed. It is
idempotent, so existing data is untouched.

### Writing a summary the extractor reads well

Section headings in capitals, one instruction per bullet:

```
Date of Discharge: 2026-09-28        <- lets "after 2 weeks" resolve to a date

DISCHARGE MEDICATIONS
- Tab. Aspirin 75 mg PO once daily after food for 30 days

FOLLOW-UP
- Review in cardiology OPD after 2 weeks

INVESTIGATIONS
- Lipid profile after 4 weeks

EMERGENCY WARNING SIGNS
- If you develop chest pain lasting more than 10 minutes, call emergency services immediately
```

A stated discharge date is the single most useful line: without it, relative
timings cannot be resolved and those items go to review rather than being
given an assumed date. That is intended behaviour — see
[`docs/safety-model.md`](docs/safety-model.md).

---

## Extraction engine

Clinical extraction runs through **Google Gemini** from the backend only; the
API key is never exposed to the browser.

Set `GEMINI_API_KEY` and `GEMINI_MODEL` in `.env` to use it.

For local development without a key, there is a second extractor:

```env
EXTRACTION_ENGINE=heuristic
ALLOW_HEURISTIC_FALLBACK=true
```

This is a **deterministic, regex-based offline extractor**. It is honest about
what it is:

- it is never selected silently — an operator has to choose it, and production
  configuration refuses it outright;
- the engine used is recorded on every `agent_runs` row and shown in the UI;
- it only ever copies spans out of the document, so evidence verification is as
  real as it is for Gemini;
- its confidence reflects how completely a line parsed, so vague wording scores
  low and is routed to human review.

With no key and no explicit fallback, pipeline runs stop safely with
`EXTRACTION_UNAVAILABLE` and create nothing. That is the intended behaviour: no
partial clinical data.

---

## Tests

```bash
cd backend && ./.venv/bin/python -m pytest tests/ -q
```

203 tests, run against a real MySQL database (`carebridge_test`), so
constraints like the unique completion key are genuinely exercised.

| File | Covers |
|---|---|
| `test_auth.py` | Login, lockout, token expiry/signature/issuer, refresh rotation and reuse detection, CSRF, role restrictions, rate limiting |
| `test_safety_gate.py` | Every gate rule and the full date-resolution ladder, as pure functions |
| `test_pipeline.py` | Persistence, evidence, idempotent retries, malformed and unavailable extraction, heading filtering |
| `test_isolation.py` | Cross-patient and cross-hospital access on every surface |
| `test_tasks_and_reviews.py` | Recurrence derivation, review decisions, activation, completion and duplicate prevention |
| `test_assistant.py` | Grounding, citations, clinical refusal, escalation, emergencies, off-topic, prompt injection, patient isolation, Tamil/Hindi |
| `test_providers_and_ingestion.py` | DB-only matching, upload validation, duplicate detection |
| `test_patient_creation.py` | Creating patients and logins, synthetic-identifier enforcement, hospital scope, and the full new-patient-to-plan flow |

### Frontend checks

```bash
cd frontend
npm run typecheck
npm run build
```

### End-to-end acceptance demo

With both servers running:

```bash
./backend/.venv/bin/python scripts/acceptance_demo.py
```

71 assertions walking the complete flow: ready check → create case → upload →
pipeline → evidence → safety gate → human decision → patient portal →
completion → MySQL verification → assistant answers, refusals and escalations →
cross-patient denial → admin changes and audit. It creates its own case, so it
is safe to run repeatedly.

---

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — components, request flow,
  the agent graph, and known limitations
- [`docs/database.md`](docs/database.md) — all 26 tables and why they are shaped
  that way
- [`docs/api.md`](docs/api.md) — every endpoint with its required role
- [`docs/safety-model.md`](docs/safety-model.md) — the safety argument, rule by
  rule, including what CareBridge deliberately will not do

---

## Honest limitations

Stated plainly, because a safety-focused system that overstates itself is worse
than one that does not.

- **Not a medical device.** No regulatory assessment has been done. No claim of
  HIPAA, GDPR, DISHA or any other compliance is made.
- **The rate limiter is in-process.** It protects a single worker. A
  multi-worker deployment needs Redis behind the same interface.
- **Provider matching is keyword-based** over a fixed synonym table. It maps
  common Indian lab and specialty terms; anything outside that table returns no
  match rather than a wrong one.
- **SMS and voice are adapter stubs.** Nothing is ever reported as delivered
  without a provider confirmation; without configuration, those notifications
  are recorded as `UNSUPPORTED`, which is what actually happened.
- **PDF ingestion is text-layer only.** Scanned documents without a text layer
  are rejected with a clear message rather than silently producing nothing. OCR
  is not included.
- **The heuristic extractor is a development aid**, not a clinical NLP system.
  It handles the structured, sectioned summaries in `backend/tests/fixtures/`
  well and would need Gemini for free-form prose.
- **Translation is template-and-glossary based** for structured items. Free-text
  care instructions are translated only when Gemini is configured; otherwise the
  original English is shown and explicitly marked as untranslated rather than
  machine-guessed.
- **The pipeline runs synchronously** inside the request. For large documents a
  queue would be better; the run record and idempotency keys are already shaped
  for that change.
