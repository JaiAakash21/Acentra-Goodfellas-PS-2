# Working on CareBridge

Rules for anyone — human or agent — changing this codebase.

CareBridge handles discharge instructions. A bug here does not corrupt a
record; it tells a patient the wrong thing about their medicine. The rules
below exist for that reason.

---

## Non-negotiable

1. **MySQL is the only datastore.** No SQLite fallback, no JSON file database,
   no hardcoded clinical arrays, no browser storage used as a database. If
   MySQL is unreachable, the app fails loudly.

2. **A model never approves a clinical instruction.** Extraction proposes;
   `agents/safety_gate.py` decides; a human resolves anything flagged. Do not
   add a model call to the gate, and do not add a path from extraction output
   to `is_active = True`.

3. **Never invent a value.** No dates, doses, frequencies, durations,
   providers, facilities, availability, citations or clinical facts. Missing
   data is `NULL`. There is no fallback date anywhere — if you find yourself
   writing `or date.today()`, stop.

4. **Evidence is immutable.** `discharge_documents.extracted_text` and
   `evidence_citations` are written once. Reviewer corrections go on the
   instruction and the task.

5. **No fake progress.** No dead buttons, no spinners over nothing, no
   optimistic UI for clinical state, no demo-user fallback, and no claiming a
   feature works without having run it.

6. **Audit meaningful actions.** Logins, uploads, pipeline runs, review
   decisions, activations, completions, access denials, admin changes. Write
   the entry inside the transaction it describes.

7. **Secrets stay out of the repo.** `.env` is ignored. The Gemini key and
   database credentials never reach the browser.

8. **Synthetic data only.** Never commit real patient, provider or employee
   data, and never let a UI imply a synthetic record is real.

---

## Where code goes

| Layer | Holds | Must not |
|---|---|---|
| `api/v1/routers/` | HTTP, auth, validation | contain business logic |
| `services/` | business rules, transactions, audit | know about HTTP |
| `agents/` | pure transformations | touch the database |
| `repositories/` | queries | |
| `models/` | SQLAlchemy tables | contain business logic |
| `intelligence/` | model client, schemas, prompts | be called from a router |

Prompts live in `intelligence/prompts/` as versioned files. Do not inline a
prompt in Python.

---

## Changing the safety gate

Each rule is one named function returning a `GateFinding`. If you add a rule:

- give it a `ReviewReasonCode` and a message a clinician can read;
- add it to `evaluate()`;
- write a test that proves it fires, and one that proves it does not fire on a
  clean item;
- add the label to `frontend/src/lib/format.ts` so the UI does not show a raw
  enum.

Loosening a rule needs a stated reason. "It flags too much" is not one —
over-flagging is the safe direction.

---

## Tests

```bash
cd backend && ./.venv/bin/python -m pytest tests/ -q
```

Tests run against real MySQL (`carebridge_test`), not SQLite, so constraints
are genuinely exercised.

A change needs a test when it touches: auth or RBAC, object scope, a gate rule,
date resolution, evidence verification, task activation, completion, provider
matching, or assistant behaviour.

Before saying something works, run it.

---

## Frontend

```bash
cd frontend && npm run typecheck && npm run build
```

- No `any`. The API client is typed against `src/types/api.ts`.
- Every control calls a real endpoint.
- Handle loading, empty and error states — all three.
- After a mutation that changes clinical state, re-read from the server rather
  than patching local state.
- Keep it accessible: labels, focus states, `aria-current`, keyboard paths.

---

## Writing for patients

- Short sentences, everyday words, address the reader as "you".
- Drug names, numbers, units and dates are copied verbatim, never translated or
  transliterated.
- Never soften or strengthen a warning sign.
- When a faithful translation is not possible, show the original and say so. A
  visible gap beats an invented sentence.
- Never phrase anything as advice. "Your summary says X" — not "you should X".

---

## Before opening a PR

- [ ] `pytest` passes
- [ ] `npm run typecheck` and `npm run build` pass
- [ ] New behaviour has tests
- [ ] No secrets, no real data
- [ ] Audit entries for anything meaningful
- [ ] Docs updated if behaviour changed
- [ ] Limitations stated honestly, not hidden
