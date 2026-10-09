# CareBridge database

MySQL 8, InnoDB, `utf8mb4`. Real foreign keys, indexes and transactions.
Schema is managed by Alembic; there is no `create_all()` in the application.

There is no SQLite, JSON-file or in-memory path. `Settings` refuses a
non-MySQL `DATABASE_URL` at startup rather than degrading.

## Tables

### Identity

| Table | Purpose |
|---|---|
| `users` | Accounts. Argon2id hash, role, lockout counters, demo flag. |
| `hospitals` | Synthetic hospitals. |
| `user_hospital_memberships` | Which hospitals a `HOSPITAL_AUTHORITY` may act in. The unit of scope enforcement. |
| `patients` | Synthetic patient records, `synthetic_mrn` never a real MRN. Created by `POST /patients` or the seed script. |
| `refresh_tokens` | SHA-256 hashes only. `family_id` groups rotations so reuse can revoke a whole session family. |

### Clinical

| Table | Purpose |
|---|---|
| `discharge_cases` | One discharge episode. Clinical facts only ever copied from the document; `NULL` when unstated. |
| `discharge_documents` | The upload. `extracted_text` is immutable; `content_hash` gives duplicate detection and run idempotency. |
| `agent_runs` | One pipeline execution: stage, status, error category, engine, counts, stage history. |
| `extracted_instructions` | One instruction before it may become a task. Carries status, confidence, date resolution method, review reason, and simplified text per language. |
| `evidence_citations` | Immutable link from an instruction to an exact source quote, with the verification result. |
| `medications` | Drug, dose, route, frequency, timing, duration. Unstated values stay `NULL`. |
| `appointments` | Purpose, specialty, location, scheduled date, original date wording. |
| `tests` | Test name, preparation, due date. |
| `warning_signs` | Verbatim emergency wording plus an approval flag. |

### Tasks

| Table | Purpose |
|---|---|
| `care_tasks` | Patient-facing item. `is_active` is the single gate on patient visibility. One row per task, not per day. |
| `task_completions` | Self-reported completion of one occurrence. `UNIQUE(task_id, occurrence_key)` is what prevents a double tick. |

### Directory

| Table | Purpose |
|---|---|
| `facilities` | Synthetic locations. |
| `providers` | Synthetic providers; `specialty` indexed for matching. |
| `provider_services` | What a provider actually offers. Matching reads only this. |
| `provider_languages` | Languages recorded against a provider. |

### Operations

| Table | Purpose |
|---|---|
| `reviews` | A human-review item: reason, machine codes, triggered rule, source quote, extracted value, reviewer, decision, edits, assigned date and its reason. |
| `audit_logs` | Append-only. No update or delete path exists in application code. |
| `notifications` | In-app by default; `delivery_status` reflects what actually happened. |
| `chatbot_sessions` / `chatbot_messages` | Assistant history with response category, cited record ids and escalation id. Content is truncated. |
| `idempotency_keys` | Makes repeated POSTs safe to retry. |

## Design decisions

**Unstated means NULL.** No sentinel strings, no empty-string placeholders.
A reviewer sees "not stated" because the column is genuinely null.

**Evidence is immutable.** Reviewer corrections land on the instruction and the
task. `discharge_documents.extracted_text` and `evidence_citations` are written
once by the pipeline and never edited, so the original is always recoverable.

**Recurrence is stored, not expanded.** A 30-day twice-daily course is one row
with a rule and a window, not 60 rows. Occurrences are derived at read time and
completions are keyed against them.

**The uniqueness constraint is the real guard.** `UNIQUE(task_id, occurrence_key)`
means two concurrent completion requests end with one row because the database
enforces it, not because the application checked first.

**Statuses are consistent.** `PENDING`, `COMPLETED`, `NEEDS_REVIEW`,
`CANCELLED`. `OVERDUE` is derived for display, never stored — a stored overdue
flag would need a job to stay true.

**Audit metadata is minimised.** Identifiers and short labels, secret-redacted.
Never raw clinical text.

## Migrations

```bash
cd backend
./.venv/bin/alembic upgrade head           # apply
./.venv/bin/alembic revision --autogenerate -m "description"
./.venv/bin/alembic downgrade -1           # roll back one
```

`alembic.ini` ships with a blank `sqlalchemy.url`; the URL comes from
`DATABASE_URL` at runtime via `alembic/env.py`, so credentials never live in a
committed file.

## Verifying the schema

```sql
SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES
WHERE TABLE_SCHEMA = 'carebridge' ORDER BY TABLE_NAME;

SELECT COUNT(*) AS foreign_keys FROM information_schema.REFERENTIAL_CONSTRAINTS
WHERE CONSTRAINT_SCHEMA = 'carebridge';
```

A correct install shows 26 application tables plus `alembic_version`, all
InnoDB, with 56 foreign keys.
