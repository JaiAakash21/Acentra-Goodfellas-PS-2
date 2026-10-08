# CareBridge AI - Backend (Member 1)

FastAPI + Firebase Firestore. **AI proposes -> deterministic rules validate -> humans resolve uncertainty ->
Firestore holds shared state -> the system remembers.** Synthetic data only; this prototype is not
production HIPAA-compliant.

## 1. Firestore architecture

```
users/{user_id}                                   role, case_ids, firebase_uid, language
providers/{provider_id}                           synthetic directory (keywords, languages)
cases/{case_id}                                   workflow_state + counters (denormalised from tasks)
  ├─ documents/{document_id}                      source-file metadata (+ synthetic text, never served by API)
  ├─ instructions/{instruction_id}                structured extraction, lint/safety/integrity results
  ├─ execution_events/{event_id}                  APPEND-ONLY ledger (create-only)
  └─ provider_matches/{match_id}                  informational matches + disclaimer
tasks/{task_id}                                   the shared patient<->coordinator task (single copy)
reviews/{review_id}                               human-in-the-loop queue
audit_logs/{audit_id}                             APPEND-ONLY audit trail (create-only)
```

```
Case ──< Document
  │
  ├──< Instruction ──1:0..1── Task ──< ProviderMatch >── Provider
  │          │                  │ ├── evidence (page/section/line/source_text)  <- mandatory
  │          │                  │ └── graph_links {instruction_id, provider_match_ids, ...}
  │          └──0..1── Review ──┘
  └──< ExecutionEvent / AuditLog   (task transitions, reviews, voice calls)
```

**Why this shape**
* `tasks` is top-level: the patient app, coordinator dashboard and voice agent all `onSnapshot` the *same*
  document (`where case_id == X`), so there is no second copy that can drift. Single-field equality queries
  only -> **no composite indexes needed**.
* `reviews` is top-level so reviewers get one queue across cases (`where status in PENDING/ESCALATED`).
* `instructions`, `execution_events`, `provider_matches`, `documents` are subcollections: always read per
  case, naturally scoped, and can't leak into cross-case queries.
* `audit_logs` is top-level (carries `case_id`) so admins can query system-wide.
* Relationships are stable IDs (`instruction_id`, `task_id`, `provider_match_ids`), never embedded copies.
* Case counters/`workflow_state` are written **in the same transaction** as the task change.

## 2. Firebase setup (your existing project)

```bash
mkdir -p secrets && mv ~/Downloads/serviceAccountKey.json secrets/     # already git-ignored
cp .env.example .env     # then confirm GOOGLE_APPLICATION_CREDENTIALS=./secrets/serviceAccountKey.json
```
The web `firebaseConfig` snippet (apiKey, appId...) is for the **Next.js frontend only** - this backend uses the
Admin SDK + service account. The frontend should `onSnapshot` on `tasks`/`cases`; deploy `firestore.rules`
(`firebase deploy --only firestore:rules`) so clients are read-only and patients can't see held tasks.
If a key ever leaked (chat, git), rotate it in Firebase Console -> Service accounts.

## 3. Run

```bash
cd backend
python -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m scripts.seed_demo_data --simulate            # writes the golden demo case into Firestore
uvicorn app.main:app --reload                          # http://localhost:8000/docs  (Swagger)
pytest -q                                              # 55 tests, in-memory store, no credentials needed
```
No credentials yet? `STORE_BACKEND=memory uvicorn app.main:app --reload` (seed with the same env var).

## 4. Try it (dev auth = `X-User-Id` header)

Users: patient `USR-1001`, other patient `USR-1002`, coordinator `USR-2001`, reviewer `USR-3001`, admin `USR-9001`.

```bash
H='-H X-User-Id:USR-2001'; B=http://localhost:8000
curl $B/health
curl $H "$B/tasks?case_id=CASE-1001"                                   # coordinator sees all 6
curl -H X-User-Id:USR-1001 "$B/tasks?case_id=CASE-1001"                # patient sees only ACTIVE/COMPLETED
curl -H X-User-Id:USR-3001 $B/reviews                                  # review queue (1 ambiguous item)
curl -X POST -H X-User-Id:USR-3001 -H 'Content-Type: application/json' \
  -d '{"action":"APPROVE","reviewer_id":"USR-3001","notes":"Reviewed against discharge instruction."}' \
  $B/reviews/<REVIEW_ID>/resolve
curl -X PATCH -H X-User-Id:USR-1001 -H 'Content-Type: application/json' \
  -d '{"status":"COMPLETED"}' $B/tasks/<CBC_TASK_ID>                   # patient completes -> coordinator sees it live
curl -X POST -H 'X-Voice-Webhook-Key: change-me-in-real-env' -H 'Content-Type: application/json' \
  -d '{"call_id":"CALL-9","status":"COMPLETED","outcome":"CONFIRMED","language":"ta"}' \
  $B/tasks/<TASK_ID>/voice-callback
curl $H $B/cases/CASE-1001/execution-summary
curl $H $B/audit/CASE-1001
```
New case: `POST /cases` (`document_text` = synthetic text with `## Section` headings and `[Page N]` markers, see
`scripts/seed_demo_data.py`) then `POST /cases/{id}/extract`. Member 2's LLM can instead POST
`{"instructions":[...]}` candidates to `/extract`; they pass the same gates.

## 5. Endpoint map

| Method | Path | Who |
|---|---|---|
| GET | `/health` | public |
| GET/POST | `/users`, `/users/me` | admin / self |
| POST/GET | `/cases`, `/cases/{id}` | coordinator,admin / any with access |
| POST | `/cases/{id}/extract` | coordinator,admin |
| GET | `/cases/{id}/instructions`, `/timeline`, `/provider-matches` | any with access (patient view filtered) |
| GET | `/cases/{id}/execution-summary`, `/audit/{id}` | coordinator, reviewer, admin |
| GET/PATCH | `/tasks`, `/tasks/{id}` | access-scoped; patients may only complete their own ACTIVE task |
| POST | `/tasks/{id}/voice-callback` | voice agent (`X-Voice-Webhook-Key`), coordinator, admin |
| GET/POST | `/reviews`, `/reviews/{id}`, `/reviews/{id}/resolve` | reviewer, admin |

Responses: `{"success":true,"data":...,"message":"..."}`; errors `{"success":false,"error":{"code","message"}}`.
Task list data = `{"case_id", "tasks":[...]}`.

## 6. Design decisions worth knowing

* **Safe task path:** `INGEST -> VALIDATING -> APPROVED -> ACTIVE` (auto, each hop audited). The brief's
  `PENDING` is represented as `ACTIVE` (= open for the patient). Ambiguous/sensitive/integrity-failed items go
  `INGEST -> VALIDATING -> NEEDS_REVIEW` and are **invisible to patients** until a reviewer approves.
* **State machine** lives only in `orchestration/transitions.py`. One deviation from the brief: `ESCALATED -> REJECTED`
  is allowed so an escalated item can be closed. Every hop writes a ledger event + audit entry in one transaction,
  guarded by an expected-status precondition (concurrent updates get `409 CONCURRENT_MODIFICATION`).
* **Pause/resume** is durable: the pause *is* the Firestore state (held task + open review + case `NEEDS_REVIEW`);
  `resolve_review` is the resume. Implemented as a plain Python node graph (`orchestration/graph.py`), wrap the
  nodes in LangGraph later if wanted - no logic would change.
* **Gates are deterministic** (`services/gates.py`): evidence match, confidence < 0.75, ambiguous/missing timing,
  missing dose/frequency/name, conflicts, medication-change language, integrity (numbers, units, negations,
  qualifiers). Nothing is ever "filled in": relative dates stay relative (`due_at` is only set from a date the
  document itself states). `BLOCKED` (no evidence / prompt-injection text) creates **no task**; it is stored on
  the instruction and audited.
* **Reviewer EDIT** can't add numbers/doses/durations absent from the source (422 `UNSUPPORTED_CLINICAL_INFO`).
  Approving an integrity-failed rewrite falls back to the clinician's original wording.
* **Voice callbacks** only record outcomes; they never change task status. Duplicate `call_id`s are idempotent.
* **Execution summary** is folded purely from ledger events and carries a "no clinical conclusions" disclaimer.
* Endpoints are sync `def` (FastAPI runs them in a threadpool) because the Firestore client is blocking.
* Extractor here is a rule-based demo stand-in (heuristic confidences); Member 2's AI replaces it via `/extract`.
* Not built (P2): reminders scheduling, notifications, analytics. Tamil text is supplied via `PATCH translated_text`
  (numerals must be preserved) by Member 4's translator.
* Not verified here: live Firestore I/O (no credentials in this environment). The `FirestoreStore` is a thin
  transactional wrapper over the same interface the 55 tests exercise - run the seed script once to confirm.
