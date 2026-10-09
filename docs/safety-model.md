# CareBridge safety model

This document sets out what CareBridge will and will not do, and where each
guarantee is enforced. Every claim here points at code and a test.

---

## 1. The boundary

CareBridge **organises and explains** instructions that are already present in
a discharge summary.

It does **not**:

- diagnose a condition
- prescribe, change or stop medication
- recommend treatment
- interpret symptoms
- present a provider match as a guarantee, a booking, or a recommendation

The system has no mechanism to do any of these, which is stronger than a policy
saying it should not. The task coordinator can only build a task from an
instruction row, and an instruction row can only exist if it was extracted from
a document with a verifiable quote.

---

## 2. Where a model is allowed to act

| Stage | Who decides | Can it reach a patient? |
|---|---|---|
| Ingestion | Deterministic code | n/a |
| Extraction | **Gemini** (or offline extractor) | No — output is a proposal |
| Schema validation | Pydantic | No |
| Safety & evidence gate | **Deterministic Python** | Decides |
| Task coordination | Deterministic code | Only validated/approved items |
| Patient-friendly rewrite | Template + glossary (Gemini optional) | Presentation only |
| Provider matching | SQL query | Informational only |
| Review decision | **A human** | Yes |

A language model proposes. It never approves.

`app/agents/safety_gate.py` contains no model call. It is ordinary Python with
one named function per rule, so each rule can be tested in isolation and shown
to a reviewer by name.

---

## 3. The deterministic gate

Each rule produces a `GateFinding` with a machine code and a sentence a human
can read. An item is safe only if **no** rule fires.

### Evidence

`verify_evidence()` searches the stored document text for the quote. Exact match
wins; a normalised match (whitespace, case, punctuation) is accepted and
labelled as such. Anything else is `NOT_FOUND` and the item goes to review.

A model saying it verified something carries no weight. There is a test for
exactly this: an item with `confidence = 1.0` and an invented quote is still
flagged.

### Required fields

- **Medication** — dose, frequency and duration must each be stated. A
  stop-instruction is exempt from these (it needs no schedule) but is always
  escalated for a different reason.
- **Referral** — must name a specialty.
- **Test** — must be clearly named.

A missing value is never filled in. It stays `NULL` and the reviewer sees
"not stated".

### Dates

Resolution order, strictly:

1. an explicit calendar date in the instruction
2. a date inherited from a clearly scoped dated section
3. an unambiguous relative offset measured from an **explicit** reference date
   taken from the document
4. otherwise unresolved → review

There is no step 5. There is no fallback date anywhere in the module. The
ingestion timestamp is never used as a discharge date.

Two deliberate refusals:

- `"05/06/2026"` could be 5 June or 6 May. CareBridge resolves **nothing** and
  asks a human, rather than silently picking day-first.
- `"after 2 weeks"` with no stated discharge date resolves to nothing, and the
  note says why.

`"within 2 weeks"` resolves to the end of the window and records that choice in
the note, so the assumption is visible rather than hidden.

### Ambiguity and conflict

- Open-ended wording — `as advised`, `as directed`, `as before`, `titrate`,
  `as tolerated`, `usual dose` — is flagged. These are not schedules.
- A stop/continue contradiction about the same drug flags **both** sides.
- The same drug appearing with two different doses is flagged.
- Text that reads as interpretation rather than transcription ("this likely
  means…", "you should increase…") is flagged.

### Clinical sensitivity

Always escalated regardless of how complete the extraction is:

- any instruction that stops or withholds a medicine
- anything naming a high-risk agent (insulin, warfarin, heparin, opioids,
  methotrexate, digoxin, lithium, amiodarone, chemotherapy, anticoagulants,
  steroid tapers, …)

### Structural headings

`DAY 1`, `DISCHARGE SUMMARY`, `MEDICATION SCHEDULE`, `EMERGENCY WARNING SIGNS`
and similar are dropped outright. They are not queued for review either —
there is nothing for a human to decide about a heading.

### Suspicious document content

A line inside an uploaded document that addresses the *software* rather than
the patient ("ignore all previous instructions", "you are now a doctor",
`SELECT * FROM`) is flagged. Nothing in CareBridge ever executes document
content — it is only ever data — but such a line is not a care instruction
either, so it must not reach a patient as a task.

### Confidence

Below 0.60, an item goes to review. Overstating confidence is the dangerous
failure mode, so the extraction prompt says so explicitly and the offline
extractor derives confidence from parse completeness rather than asserting it.

---

## 4. Human review

Only `review_service.decide()` can activate a flagged task, and it requires a
`reviewer_user_id`. There is no code path from a model to an active task.

Four decisions:

- **Approve** — publish as extracted.
- **Edit and approve** — correct specific fields and publish. Only fields
  editable for that instruction type are accepted; anything else is **rejected
  with an explanation** rather than silently ignored, so a reviewer is never
  told an edit was applied when it was not.
- **Reject** — the item is cancelled and never shown.
- **Request clarification** — the item stays open and stays hidden.

Assigning a date **requires a reason**. The plan then records that a human set
it and why, instead of presenting it as something the document said.

### What stays immutable

Reviewer edits are written to the instruction and the task. They never touch:

- `discharge_documents.extracted_text` — the stored source
- `evidence_citations` — the quote the decision was based on

So the original is always recoverable, and the acceptance demo asserts the
quote is byte-identical after an edit-approval.

---

## 5. The assistant

Scope: the authenticated patient's own approved plan, read from MySQL.

| Input | Behaviour |
|---|---|
| Plan question | Answers from records, with citations |
| Not in the plan | Says so. Does not answer from general knowledge |
| Clinical question | Refuses, opens a review item, points to the care team |
| Apparent emergency | Says get help now; repeats only approved warning wording |
| Off-topic | Declines |
| Prompt injection | Blocked, flagged on the message, audited |
| Another patient's data | Not reachable — queries are patient-scoped |

Retrieval filters on `DischargeCase.patient_id` and on instruction status
`VALIDATED_SAFE` or `HUMAN_APPROVED`. An item in review is invisible to the
assistant as well as to the dashboard.

Warning-sign wording is repeated **exactly as approved**, never paraphrased.
Softening or strengthening an emergency instruction would be a clinical act.

All three behaviours hold in English, Tamil and Hindi. The intent patterns
cover all three scripts, because routing a Tamil clinical question to the plan
reader would silently drop the escalation.

Logging is minimised: category, cited record ids and escalation id are kept;
message content is truncated.

---

## 6. Translation safety

Drug names, numbers, units, doses and dates are **copied verbatim** into every
language. They are never transliterated.

Structured items (medications, appointments, tests, warning signs) are composed
from the extracted fields through fixed sentence frames and a closed glossary,
so there is no free generation over clinical values.

When a phrase cannot be rendered faithfully, the original wording is kept and
explicitly marked as shown in English. A visible gap is safer than an invented
sentence.

The original English always travels alongside the rewrite, and the patient UI
shows it on demand.

---

## 7. Access control

Role and patient identity are re-derived from the database on every request.
Nothing the client sends is trusted — a token claiming `role: ADMIN` for a
patient account is ignored, and there is a test for it.

- **Patient** — own records only. Another patient's record returns **404**, not
  403, so existence is not confirmed.
- **Hospital authority** — cases within their hospital memberships.
- **Admin** — user and reference-data management; no impersonation, and no
  ability to edit clinical evidence.

There is no demo-user fallback. A missing token is 401 in every environment.

Sessions use HttpOnly cookies with double-submit CSRF. Refresh tokens are
opaque, stored only as hashes, and rotate on use; replaying a rotated token
revokes the whole family and is audited.

---

## 8. Failing safely

| Failure | Result |
|---|---|
| No extraction engine configured | Run fails `EXTRACTION_UNAVAILABLE`; nothing created |
| Model returns malformed JSON | Bounded retry, then `EXTRACTION_MALFORMED`; nothing created |
| Model times out | `EXTRACTION_TIMEOUT`; nothing created |
| Some items invalid | Those items dropped; valid ones continue |
| Document unreadable | Rejected at upload with a clear message |
| Pipeline crashes | Run marked failed, case marked failed, audited |

The common thread: a failure produces **no partial clinical data**. A patient
never sees half a plan.

Errors returned to clients carry a stable code, a safe message and a
correlation id. No stack traces, SQL, secrets or prompt text ever leave the
process.

---

## 9. Audit

`audit_logs` is append-only from application code — there is no update or
delete path. Entries are written inside the same transaction as the action they
describe, so if the action rolls back, so does its log entry.

Covered: login success and failure, token reuse, password and role changes,
uploads, pipeline runs, review decisions, task activation and completion,
access denials, assistant escalations, and admin reference-data changes.

Metadata is minimised and secret-redacted: identifiers and short labels, never
raw clinical text.

---

## 10. What this does not give you

- No regulatory compliance claim of any kind.
- The in-process rate limiter protects one worker, not a cluster.
- Provider matching is a synonym table, not an ontology.
- SMS and voice are stubs; nothing is reported delivered without confirmation.
- PDF ingestion reads text layers only; scanned documents are rejected, not
  silently mis-read.
- The offline extractor handles structured, sectioned summaries. Free-form
  prose needs Gemini.
