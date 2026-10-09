# CareBridge API

Base path `/api/v1`. Interactive docs at `/docs`, schema at `/openapi.json`.

## Authentication

Login sets three cookies:

| Cookie | Flags | Purpose |
|---|---|---|
| `carebridge_access` | HttpOnly, SameSite | Short-lived access token |
| `carebridge_refresh` | HttpOnly, SameSite, path-scoped to `/api/v1/auth` | Rotating refresh token |
| `carebridge_csrf` | readable by JS | Echoed back in `X-CSRF-Token` |

State-changing requests authenticated by cookie must send
`X-CSRF-Token`. Requests using `Authorization: Bearer` are not cookie-driven
and are therefore CSRF-exempt.

## Errors

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "Human-readable, safe to display.",
    "details": {},
    "correlation_id": "a1b2c3d4e5f6"
  }
}
```

No stack traces, SQL, secrets or prompt text ever reach a client.

| Status | Meaning |
|---|---|
| 401 | Not authenticated |
| 403 | Authenticated but not permitted |
| 404 | Not found, **or** hidden for privacy (another patient's record) |
| 409 | Conflict (duplicate completion, already-decided review, run in flight) |
| 413 | Upload too large |
| 422 | Validation failed |
| 429 | Rate limited |
| 503 | Extraction engine unavailable |

---

## Health

| Method | Path | Roles |
|---|---|---|
| GET | `/health/live` | public |
| GET | `/health/ready` | public — checks MySQL, migrations and the extraction engine |

## Auth

| Method | Path | Roles |
|---|---|---|
| POST | `/auth/login` | public (rate limited) |
| POST | `/auth/refresh` | valid refresh token |
| POST | `/auth/logout` | any |
| GET | `/auth/me` | any |
| POST | `/auth/change-password` | any (revokes all sessions) |

## Patients

| Method | Path | Roles |
|---|---|---|
| GET | `/patients/me` | PATIENT |
| GET | `/patients/me/plan` | PATIENT |
| POST | `/patients` | HOSPITAL_AUTHORITY (own hospitals), ADMIN |
| GET | `/patients` | HOSPITAL_AUTHORITY, ADMIN (scoped) |
| GET | `/patients/{id}` | own record, or staff in scope |
| GET | `/patients/{id}/plan` | own record, or staff in scope |

`POST /patients` creates a **synthetic** record. The identifier is generated
unless supplied, and a supplied one must start with `SYN-` so it cannot be
mistaken for a real MRN. Passing `login_email` and `login_password` together
also creates the patient's portal account; passing only one is rejected.

## Cases

| Method | Path | Roles |
|---|---|---|
| GET | `/cases` | HOSPITAL_AUTHORITY (own hospitals), ADMIN |
| GET | `/cases/metrics` | HOSPITAL_AUTHORITY, ADMIN |
| POST | `/cases` | HOSPITAL_AUTHORITY, ADMIN |
| GET | `/cases/{id}` | staff in scope |
| GET | `/cases/{id}/documents` | staff in scope |
| GET | `/cases/{id}/documents/{documentId}` | staff in scope — raw text preview |
| POST | `/cases/{id}/documents` | staff in scope — `.txt` / `.pdf`, ≤ 10 MB |
| POST | `/cases/{id}/pipeline-runs` | staff in scope |
| GET | `/cases/{id}/runs` | staff in scope |
| GET | `/cases/{id}/instructions` | staff in scope |
| GET | `/cases/{id}/tasks` | staff in scope |
| GET | `/agent-runs/{id}` | staff in scope |

`POST /cases/{id}/pipeline-runs` is idempotent: a completed run over the same
document is returned rather than repeated. Pass `{"force": true}` for a fresh
run.

## Tasks and calendar

| Method | Path | Roles |
|---|---|---|
| GET | `/tasks` | PATIENT — active tasks only |
| GET | `/tasks/today` | PATIENT — checklist for the patient's local date |
| GET | `/tasks/timeline` | PATIENT |
| GET | `/tasks/progress` | PATIENT |
| GET | `/tasks/completions` | PATIENT |
| GET | `/tasks/{id}` | PATIENT (own) |
| POST | `/tasks/{id}/occurrences/{occurrenceKey}/complete` | PATIENT (own) |
| GET | `/calendar?start_date=&end_date=` | PATIENT — max 120 days |
| GET | `/calendar/occurrences?start_date=&end_date=` | PATIENT |

`occurrenceKey` is `YYYY-MM-DD_slot`, for example `2026-10-09_0`.

## Reviews

| Method | Path | Roles |
|---|---|---|
| GET | `/reviews` | HOSPITAL_AUTHORITY (own hospitals), ADMIN |
| GET | `/reviews/{id}` | staff in scope |
| POST | `/reviews/{id}/approve` | staff in scope |
| POST | `/reviews/{id}/edit-approve` | staff in scope |
| POST | `/reviews/{id}/reject` | staff in scope |
| POST | `/reviews/{id}/request-clarification` | staff in scope |

Approve and edit-approve accept `assigned_date`; supplying one **requires**
`assigned_date_reason`. Edit-approve accepts only fields editable for that
instruction type and rejects anything else with the list of allowed fields.

## Evidence

| Method | Path | Roles |
|---|---|---|
| GET | `/evidence/{id}` | staff in scope, or the patient for their own approved items |
| GET | `/evidence/instructions/{instructionId}` | same |

Returns the quote, its location, the verification result and surrounding
context.

## Providers

| Method | Path | Roles |
|---|---|---|
| GET | `/providers` | any authenticated |
| GET | `/providers/match` | any authenticated |

Every response carries the disclaimer: informational match only, not a booking
or a medical recommendation. An unmatched need returns an empty list with a
note, never an invented provider.

## Assistant

| Method | Path | Roles |
|---|---|---|
| POST | `/chat/sessions` | PATIENT |
| GET | `/chat/sessions/{uid}` | PATIENT (own) |
| POST | `/chat/sessions/{uid}/messages` | PATIENT (own) |

Replies carry a `category`: `PLAN_ANSWER`, `NOT_IN_PLAN`,
`CLINICAL_ESCALATION`, `EMERGENCY_GUIDANCE`, `OFF_TOPIC_DECLINED`,
`INJECTION_BLOCKED`, `LANGUAGE_CLARIFICATION`, `GREETING`.

## Notifications

| Method | Path | Roles |
|---|---|---|
| GET | `/notifications` | any |
| POST | `/notifications/{id}/read` | owner only |

## Admin

| Method | Path | Roles |
|---|---|---|
| GET | `/admin/users` | ADMIN |
| POST | `/admin/users` | ADMIN |
| PATCH | `/admin/users/{id}` | ADMIN |
| GET | `/admin/hospitals` | HOSPITAL_AUTHORITY, ADMIN |
| GET | `/admin/facilities` | ADMIN |
| POST | `/admin/facilities` | ADMIN |
| POST | `/admin/providers` | ADMIN |
| PATCH | `/admin/providers/{id}` | ADMIN |
| POST | `/admin/providers/{id}/services` | ADMIN |
| POST | `/admin/providers/{id}/languages` | ADMIN |
| GET | `/admin/audit-logs` | HOSPITAL_AUTHORITY (own scope), ADMIN (all) |
| GET | `/admin/system-health` | ADMIN |

Admins cannot change their own role or deactivate themselves. Clinical evidence
is not editable through any admin endpoint.

## Rate limits

Per minute, per key: 10 on login (by IP and by email), 30 on sensitive
endpoints (refresh, password change, upload, pipeline run, completion, chat).
In-process — a multi-worker deployment needs shared state.
