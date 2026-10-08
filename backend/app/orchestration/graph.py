"""CareBridge workflow as an explicit node graph.

    document_extractor -> instruction_extractor -> actionability_gate -> safety_gate -> task_planner
    -> provider_matcher -> patient_rewrite -> integrity_check -> human_review -> state_updater

Lightweight Python state machine (no LangGraph dependency): every node is a plain function over
`PipelineState`, so the same nodes can be wrapped in a langgraph.StateGraph later without changes.

PAUSE / RESUME: the "pause" is durable - it is the Firestore state itself. Items routed to review are
persisted as tasks in NEEDS_REVIEW with an open `reviews/*` doc and the case sits in workflow_state
NEEDS_REVIEW. `review_service.resolve_review` is the resume: it advances the held task, and the
shared case counters/workflow_state are recomputed in the same atomic write. A server restart loses nothing.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.errors import AppError, Unprocessable
from app.models.enums import LintStatus
from app.orchestration.states import Item, PipelineState
from app.schemas.audit import AuditEvent  # noqa: F401  (documentation of ledger shape)
from app.schemas.instruction import Instruction
from app.schemas.task import Evidence, GraphLinks, Task
from app.services import extraction, gates
from app.services.audit_service import SYSTEM, Actor, audit_op
from app.services.case_state import compute_case_fields
from app.services.execution_service import event_op
from app.services.provider_service import MATCHABLE, match_op, match_providers
from app.services.review_service import build_review
from app.services.task_service import transition_task
from app.store import SERVER_TS, create_op, update_op
from app.utils.common import new_id

CHUNK = 400  # Firestore transactions are capped at 500 writes


def _trace(state: PipelineState, node: str, **info) -> None:
    state.trace.append({"node": node, "at": datetime.now(timezone.utc).isoformat(), **info})


def document_extractor(state: PipelineState, store) -> None:
    doc = store.get(f"cases/{state.case['case_id']}/documents/{state.case['document_id']}") or {}
    state.text = state.text or doc.get("text")
    if not state.text and not state.supplied:
        raise Unprocessable("No document text or instructions available to extract.", code="NO_SOURCE")
    _trace(state, "document_extractor", source="supplied" if state.supplied else "document_text")


def instruction_extractor(state: PipelineState, store) -> None:
    if state.supplied:
        state.items = [Item(c, extractor="external-ai") for c in state.supplied]
    else:
        cands, flagged = extraction.extract_from_text(state.text)
        state.items, state.flagged = [Item(c) for c in cands], flagged
    if not state.items:
        raise Unprocessable("No supported follow-up instructions were found.", code="NOTHING_EXTRACTED")
    _trace(state, "instruction_extractor", extracted=len(state.items), untrusted_lines_ignored=len(state.flagged))


def actionability_gate(state: PipelineState, store) -> None:
    conflicts = gates.find_conflicts([i.candidate for i in state.items])
    for idx, it in enumerate(state.items):
        it.lint = gates.lint_instruction(it.candidate)
        if idx in conflicts and it.lint.status == "PASS":
            it.lint = gates.LintResult(LintStatus.NEEDS_REVIEW, [conflicts[idx]])
        elif idx in conflicts and conflicts[idx] not in it.lint.codes:
            it.lint.status = LintStatus.NEEDS_REVIEW
            it.lint.codes.append(conflicts[idx])
    _trace(state, "actionability_gate", **{s: sum(1 for i in state.items if i.lint.status == s)
                                           for s in ("PASS", "NEEDS_REVIEW", "BLOCKED")})


def safety_gate(state: PipelineState, store) -> None:
    for it in state.items:
        it.safety = gates.safety_gate(it.candidate, it.lint)
        if it.safety == "SENSITIVE" and "SENSITIVE_MEDICATION_CHANGE" not in it.lint.codes:
            it.lint.codes.append("SENSITIVE_MEDICATION_CHANGE")
    _trace(state, "safety_gate")


def task_planner(state: PipelineState, store) -> None:
    for it in state.items:
        it.instruction_id = new_id("INS")
        if it.lint.status == "BLOCKED" or it.safety == "BLOCKED":
            it.route = "NO_TASK"
        elif it.lint.status == "NEEDS_REVIEW" or it.safety == "SENSITIVE":
            it.route = "REVIEW"
        else:
            it.route = "SAFE"
        if it.route != "NO_TASK":
            it.task_id = new_id("TASK")
        it.reason_codes = list(it.lint.codes)
    _trace(state, "task_planner", **{r: sum(1 for i in state.items if i.route == r)
                                     for r in ("SAFE", "REVIEW", "NO_TASK")})


def provider_matcher(state: PipelineState, store) -> None:
    providers = store.list("providers")
    for it in state.items:
        if it.route == "SAFE" and it.candidate.type.value in MATCHABLE:
            it.provider_matches = match_providers(it.candidate.title, it.candidate.original_text,
                                                  state.case.get("language", "en"), providers)
    _trace(state, "provider_matcher", matched=sum(1 for i in state.items if i.provider_matches))


def patient_rewrite(state: PipelineState, store) -> None:
    for it in state.items:
        c = it.candidate
        it.patient_text = c.patient_friendly_text or extraction.rewrite_for_patient(c.type, c.original_text, c.title)
    _trace(state, "patient_rewrite")


def integrity_check(state: PipelineState, store) -> None:
    for it in state.items:
        if it.route == "NO_TASK":
            continue
        med = it.candidate.medication.name if it.candidate.medication else None
        it.integrity = gates.integrity_check(it.candidate.original_text, it.patient_text, med)
        if not it.integrity.passed:
            it.reason_codes.append("INTEGRITY_FAILED")
            it.provider_matches = []
            if it.route == "SAFE":
                it.route = "REVIEW"
    _trace(state, "integrity_check", failed=sum(1 for i in state.items if i.integrity and not i.integrity.passed))


def human_review(state: PipelineState, store) -> None:
    state.paused = any(i.route == "REVIEW" for i in state.items)
    _trace(state, "human_review", paused=state.paused,
           pending=sum(1 for i in state.items if i.route == "REVIEW"))


def state_updater(state: PipelineState, store) -> None:
    case = state.case
    cid, actor = case["case_id"], state.actor
    ops = []
    blocked = 0
    for ln in state.flagged:
        ops.append(audit_op(SYSTEM, "UNTRUSTED_CONTENT_IGNORED", "DOCUMENT", case["document_id"], cid,
                            metadata={"line": ln["line"], "page": ln["page"]}))  # line text is NOT logged
    task_ids: list[str] = []
    for it in state.items:
        c = it.candidate
        ev = Evidence(document_id=case["document_id"], page=c.source.page, section=c.source.section,
                      line_start=c.source.line_start, line_end=c.source.line_end, source_text=c.source.text)
        integrity_failed = bool(it.integrity and not it.integrity.passed)
        rec = {"SAFE": "CREATE_TASK", "REVIEW": "REVIEW_REQUIRED", "NO_TASK": "NO_TASK"}[it.route]
        ins = Instruction(
            **c.model_dump(mode="json"), instruction_id=it.instruction_id, case_id=cid,
            lint_status=it.lint.status, reason_codes=list(dict.fromkeys(it.reason_codes)),
            reasons=[gates.REASONS.get(x, x) for x in dict.fromkeys(it.reason_codes)],
            safety_status=it.safety, integrity_status="INTEGRITY_FAILED" if integrity_failed else "PASS",
            task_recommendation=rec, task_id=it.task_id, extractor=it.extractor).model_dump(mode="json")
        ins["created_at"] = SERVER_TS
        ops.append(create_op(f"cases/{cid}/instructions/{it.instruction_id}", ins))
        ops.append(audit_op(actor, "INSTRUCTION_EXTRACTED", "INSTRUCTION", it.instruction_id, cid, None,
                            it.route, {"type": c.type.value, "lint": it.lint.status.value}))
        if it.route == "NO_TASK":
            blocked += 1
            ops.append(audit_op(SYSTEM, "INSTRUCTION_BLOCKED", "INSTRUCTION", it.instruction_id, cid,
                                metadata={"reason_codes": it.reason_codes}))
            continue

        match_ids = []
        for m in it.provider_matches:
            mop, mid = match_op(cid, it.task_id, m)
            ops.append(mop)
            match_ids.append(mid)
        review_id = None
        if it.route == "REVIEW":
            rop, review_id, _ = build_review(cid, it.task_id, it.instruction_id, c.title, c.original_text,
                                             c.source.model_dump(mode="json"),
                                             list(dict.fromkeys(it.reason_codes)), c.confidence)
            ops.append(rop)
        task = Task(
            task_id=it.task_id, case_id=cid, patient_id=case["patient_id"], instruction_id=it.instruction_id,
            type=c.type, title=c.title, description=it.patient_text, original_text=c.original_text,
            patient_friendly_text=it.patient_text, translated_text=c.translated_text, lint_status=it.lint.status,
            safety_status=it.safety, integrity_status="INTEGRITY_FAILED" if integrity_failed else "PASS",
            reason_codes=list(dict.fromkeys(it.reason_codes)),
            priority="HIGH" if c.type.value == "WARNING_SIGN" else "NORMAL",
            due_at=None, due_date_type=c.date_type, relative_days=c.relative_days, evidence=ev,
            graph_links=GraphLinks(instruction_id=it.instruction_id, provider_match_ids=match_ids),
            review_id=review_id).model_dump(mode="json")
        if c.due_date:
            task["due_at"] = c.due_date.isoformat()  # only ever a date the document itself states
        task.update(created_at=SERVER_TS, updated_at=SERVER_TS)
        ops.append(create_op(f"tasks/{it.task_id}", task))
        ops.append(event_op(cid, it.task_id, "TASK_CREATED", actor, None, "INGEST",
                            {"title": c.title, "type": c.type.value}))
        ops.append(audit_op(actor, "TASK_CREATED", "TASK", it.task_id, cid, None, "INGEST",
                            {"instruction_id": it.instruction_id}))
        task_ids.append(it.task_id)

    for i in range(0, len(ops), CHUNK):
        store.apply(ops[i:i + CHUNK])

    for it in state.items:  # advance each task through the deterministic state machine
        if it.route == "SAFE":
            transition_task(store, it.task_id, ["VALIDATING", "APPROVED", "ACTIVE"], SYSTEM,
                            metadata={"gate": "PASS"})
        elif it.route == "REVIEW":
            reason = gates.REASONS.get(it.reason_codes[0], it.reason_codes[0]) if it.reason_codes else "Needs review"
            transition_task(store, it.task_id, ["VALIDATING", "NEEDS_REVIEW"], SYSTEM,
                            metadata={"reason": reason, "reason_codes": list(dict.fromkeys(it.reason_codes))})

    refresh_case(store, cid, extra={"blocked_instruction_count": blocked, "pipeline_trace": state.trace,
                                    "last_extracted_at": SERVER_TS})
    _trace(state, "state_updater", tasks=len(task_ids))


def refresh_case(store, case_id: str, extra: dict | None = None) -> dict:
    """Recompute counters + workflow_state from the tasks (the resume point after any review)."""
    tasks = store.list("tasks", {"case_id": case_id})
    case = store.get(f"cases/{case_id}") or {}
    blocked = (extra or {}).get("blocked_instruction_count", case.get("blocked_instruction_count", 0))
    store.apply([update_op(f"cases/{case_id}", {**compute_case_fields(tasks, blocked), **(extra or {})})])
    return store.get(f"cases/{case_id}")


GRAPH = [("document_extractor", document_extractor), ("instruction_extractor", instruction_extractor),
         ("actionability_gate", actionability_gate), ("safety_gate", safety_gate), ("task_planner", task_planner),
         ("provider_matcher", provider_matcher), ("patient_rewrite", patient_rewrite),
         ("integrity_check", integrity_check), ("human_review", human_review), ("state_updater", state_updater)]


def run_pipeline(store, case: dict, actor: Actor, text: str | None = None, supplied=None) -> PipelineState:
    cid = case["case_id"]
    store.apply([update_op(f"cases/{cid}", {"workflow_state": "EXTRACTING", "status": "PROCESSING",
                                            "updated_at": SERVER_TS}),
                 audit_op(actor, "EXTRACTION_STARTED", "CASE", cid, cid, case.get("workflow_state"), "EXTRACTING")])
    state = PipelineState(case=case, actor=actor, text=text, supplied=supplied)
    try:
        for _name, node in GRAPH:
            node(state, store)
    except AppError:
        _fail(store, cid, actor)
        raise
    except Exception as e:  # never leak internals to the client
        _fail(store, cid, actor, type(e).__name__)
        raise AppError("Extraction failed.", code="PIPELINE_FAILED", status_code=500) from e
    return state


def _fail(store, cid: str, actor: Actor, err: str | None = None) -> None:
    store.apply([update_op(f"cases/{cid}", {"workflow_state": "FAILED", "status": "FAILED", "updated_at": SERVER_TS}),
                 audit_op(actor, "PIPELINE_FAILED", "CASE", cid, cid, "EXTRACTING", "FAILED",
                          {"error": err} if err else {})])
