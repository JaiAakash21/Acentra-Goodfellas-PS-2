# CareBridge architecture

## Layout

```
carebridge/
  AGENT.md                     contributor rules
  README.md
  .env.example
  docs/
  scripts/
    seed_demo_data.py          idempotent synthetic seed
    create_admin.py            create an admin account
    acceptance_demo.py         end-to-end assertions against a live API
  backend/
    alembic/                   migrations
    app/
      api/v1/routers/          thin HTTP layer
      agents/                  the pipeline: ingestion, dates, gate, coordinator,
                               language, provider match, LangGraph graph, state
      core/                    config, logging, errors, middleware, deps
      db/                      engine and session
      intelligence/            Gemini client, extraction schema, offline
                               extractor, versioned prompts
      models/                  SQLAlchemy tables
      schemas/                 Pydantic request/response shapes
      security/                passwords, tokens, rate limiting
      services/                business logic and transactions
    tests/
  frontend/
    src/app/                   routes (login, patient, hospital, admin)
    src/components/            shared UI
    src/hooks/                 auth context
    src/lib/                   typed API client, i18n, formatting
    src/types/                 API types
```

Routers stay thin: they authenticate, authorise, validate, and call a service.
Services own transactions and business rules. Agents are pure transformations
and touch no database.

---

## Request flow

```
Browser
  │  HttpOnly cookies + X-CSRF-Token
  ▼
CorrelationIdMiddleware   assigns a correlation id, logs the request
BodySizeLimitMiddleware   rejects oversized uploads before buffering
CsrfMiddleware            double-submit check on cookie-authenticated writes
SecurityHeadersMiddleware nosniff, DENY, no-referrer, no-store
  ▼
Router  →  get_current_user()  decodes the token, re-reads the user from MySQL
        →  require_roles()     role allow-list
        →  assert_*_scope()    object-level scope
  ▼
Service  →  transaction  →  audit entry  →  commit
```

Two details worth calling out:

**Authorization facts come from the database, not the token.** The token
carries a subject; role, patient id and hospital memberships are re-derived on
every request. A forged claim changes nothing.

**Audit entries are written inside the transaction they describe.** If the
action rolls back, so does its log entry. There is no window where the log
claims something that did not happen.

---

## The agent graph

LangGraph state machine in `app/agents/graph.py`:

```
ingest → extract → validate → safety_gate → coordinate → language → done
   │        │          │           │             │           │
   └────────┴──────────┴───────────┴─────────────┴───────────┴──→ fail
```

Every edge is conditional on `status != FAILED`, so a failure short-circuits
to `fail` and no later node runs.

The nodes are pure: they transform `PipelineState` and never write to MySQL.
`pipeline_service.execute_pipeline()` runs the graph, then persists the whole
result in one transaction. That keeps retries idempotent and makes every node
unit-testable without a database.

| Node | Responsibility |
|---|---|
| `ingest` | Confirm the stored text is usable |
| `extract` | Run Gemini or the offline extractor; bounded retries |
| `validate` | Enforce the Pydantic contract; drop invalid items rather than repair them |
| `safety_gate` | Run every deterministic rule; resolve dates; verify evidence |
| `coordinate` | Assign stable dedupe keys |
| `language` | Produce patient-friendly text per language |
| `done` / `fail` | Terminal status and timestamps |

### Idempotency

A completed run over the same `(case, document)` is reused rather than
repeated. A second run creates no new instructions, tasks or reviews — the seed
script and the test suite both assert this. A run already in flight for the
case returns `409` rather than racing.

Tasks carry a `dedupe_key` unique per case, so a forced re-run updates rather
than duplicates.

---

## Task scheduling

A recurring medication is **one row**, not one row per day. The row carries a
recurrence rule, a date window and per-day slots. Individual days are addressed
through a derived `occurrence_key` of `YYYY-MM-DD_slot`.

This matters for two reasons:

- A 30-day twice-daily course is 1 row, not 60.
- A unique constraint on `(task_id, occurrence_key)` is what actually prevents
  a double tick. Two concurrent completion requests end with one row because
  the database says so, not because the application checked first.

The separator is `_` rather than `#` because the key travels in a URL path
segment, where `#` would be parsed as a fragment and truncate the request.

Slots are display conveniences so a patient can tick off each dose. They are
overridden whenever the document states a time, and they are never presented as
a clinical instruction.

---

## Frontend

Next.js App Router, all portal pages client-rendered because every one of them
needs the authenticated session.

- **Auth** — `useAuth` asks the server who it is on mount. The access token is
  never written to `localStorage`; the session lives in HttpOnly cookies and
  the client only caches the user object.
- **API client** — one typed module. Every error becomes an `ApiError` carrying
  the server's code, message and correlation id.
- **No optimistic clinical state** — after a completion the UI re-reads the
  checklist and progress from the server rather than guessing. A tick that did
  not persist must not look like it did.
- **i18n** — the UI translates itself; clinical content arrives already
  rewritten by the language agent, with the original available alongside.

---

## Configuration

`Settings.validate_runtime()` runs before the first request and raises on:

- a missing `DATABASE_URL`, or one that is not MySQL
- a missing `JWT_SECRET`, or a short one outside development
- `COOKIE_SECURE=false`, demo accounts, or the heuristic fallback in production

Non-fatal conditions become startup warnings — notably which extraction engine
is actually in use.

---

## Known limitations

- **Rate limiting is in-process.** It protects a single worker. The
  `SlidingWindowLimiter` interface is small enough to swap for Redis.
- **The pipeline runs synchronously** inside the request. The `agent_runs`
  table and idempotency keys are already shaped for a queue.
- **No background scheduler.** Notifications are created by pipeline and review
  events; due-date reminders would need a worker.
- **PDF text layers only.** Scanned documents are rejected with a clear
  message; OCR is out of scope.
- **Provider matching is a synonym table.** Good for the common Indian lab and
  specialty terms it covers, silent on anything else — which is the intended
  failure direction.
