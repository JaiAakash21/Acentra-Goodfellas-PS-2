"""LangGraph state machine for the CareBridge pipeline.

    ingest -> extract -> validate -> safety_gate -> coordinate -> language -> done

The graph is pure: nodes transform state and never touch the database. The
calling service persists the result in one transaction. That keeps retries
idempotent and makes every node directly unit-testable.

If extraction fails or returns malformed output after its retry budget, the
graph routes to `fail` and no instruction, task or review is produced.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, StateGraph
from pydantic import ValidationError

from app.agents import date_rules, safety_gate
from app.agents.ingestion import section_for_offset
from app.agents.language import simplify_instruction
from app.agents.state import InstructionDraft, PipelineState
from app.core.logging import get_logger
from app.intelligence.extraction_schema import ExtractedItem, ExtractionResult
from app.models.enums import ErrorCategory, RunStage, RunStatus

logger = get_logger("carebridge.pipeline")


def _mark(state: PipelineState, stage: RunStage) -> dict[str, Any]:
    history = list(state.get("stage_history") or [])
    history.append(
        {
            "stage": stage.value,
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )
    return {"stage": stage.value, "stage_history": history}


def _fail(
    state: PipelineState, category: ErrorCategory, message: str
) -> dict[str, Any]:
    logger.warning(
        f"pipeline failed: {category.value}",
        extra={"event": "pipeline_fail", "run_id": state.get("run_id")},
    )
    return {
        **_mark(state, RunStage.FAILED),
        "status": RunStatus.FAILED.value,
        "error_category": category.value,
        "error_message": message[:500],
        "finished_at": datetime.now(timezone.utc).replace(tzinfo=None),
    }


# --- Nodes -----------------------------------------------------------------


def node_ingest(state: PipelineState) -> dict[str, Any]:
    """Text is already stored; this node validates it is usable."""
    text = state.get("document_text") or ""
    if len(text.strip()) < 40:
        return _fail(
            state,
            ErrorCategory.DOCUMENT_UNREADABLE,
            "The stored document text is too short to contain follow-up instructions.",
        )
    return {**_mark(state, RunStage.INGEST), "status": RunStatus.RUNNING.value}


def node_extract(state: PipelineState) -> dict[str, Any]:
    """Run the configured extractor. No silent engine substitution happens here."""
    if state.get("status") == RunStatus.FAILED.value:
        return {}

    engine = state.get("engine", "unavailable")
    text = state["document_text"]
    updates: dict[str, Any] = {**_mark(state, RunStage.EXTRACT)}

    if engine == "unavailable":
        return _fail(
            state,
            ErrorCategory.EXTRACTION_UNAVAILABLE,
            "No extraction engine is configured. Set GEMINI_API_KEY, or choose "
            "EXTRACTION_ENGINE=heuristic explicitly for offline development.",
        )

    if engine == "heuristic":
        from app.intelligence.heuristic_extractor import extract as heuristic_extract

        try:
            result = heuristic_extract(text)
        except Exception as exc:  # noqa: BLE001
            return _fail(
                state,
                ErrorCategory.EXTRACTION_MALFORMED,
                f"Offline extractor failed: {type(exc).__name__}",
            )
        return {
            **updates,
            "extraction": result,
            "attempt_count": 1,
            "model_name": "deterministic-heuristic-v1",
        }

    from app.intelligence.gemini_client import (
        GeminiMalformedResponse,
        GeminiTimeout,
        GeminiUnavailable,
        build_extraction_prompt,
        call_gemini,
        extract_json_object,
    )

    prompt = build_extraction_prompt(text)
    try:
        call = call_gemini(prompt)
    except GeminiTimeout as exc:
        return _fail(state, ErrorCategory.EXTRACTION_TIMEOUT, str(exc))
    except GeminiMalformedResponse as exc:
        return _fail(state, ErrorCategory.EXTRACTION_MALFORMED, str(exc))
    except GeminiUnavailable as exc:
        return _fail(state, ErrorCategory.EXTRACTION_UNAVAILABLE, str(exc))

    try:
        payload = extract_json_object(call.text)
    except GeminiMalformedResponse as exc:
        return _fail(state, ErrorCategory.EXTRACTION_MALFORMED, str(exc))

    return {
        **updates,
        "extraction": payload,  # validated in the next node
        "attempt_count": call.attempts,
        "model_name": call.model,
    }


def node_validate(state: PipelineState) -> dict[str, Any]:
    """Enforce the Pydantic contract. Invalid items are dropped, not repaired."""
    if state.get("status") == RunStatus.FAILED.value:
        return {}

    raw = state.get("extraction")
    updates: dict[str, Any] = {**_mark(state, RunStage.VALIDATE)}

    if isinstance(raw, ExtractionResult):
        result = raw
    elif isinstance(raw, dict):
        try:
            result = ExtractionResult.model_validate(raw)
        except ValidationError:
            # Retry item-by-item so one bad entry cannot discard a whole document.
            items: list[ExtractedItem] = []
            for candidate in (raw.get("items") or [])[:300]:
                try:
                    items.append(ExtractedItem.model_validate(candidate))
                except ValidationError:
                    continue
            if not items:
                return _fail(
                    state,
                    ErrorCategory.EXTRACTION_MALFORMED,
                    "Extractor output did not satisfy the required schema.",
                )
            from app.intelligence.extraction_schema import DocumentFacts

            try:
                facts = DocumentFacts.model_validate(raw.get("document_facts") or {})
            except ValidationError:
                facts = DocumentFacts()
            result = ExtractionResult(document_facts=facts, items=items)
    else:
        return _fail(
            state,
            ErrorCategory.EXTRACTION_MALFORMED,
            "Extractor returned no usable payload.",
        )

    facts = result.document_facts
    reference = date_rules.parse_document_date(facts.discharge_date_text)

    return {
        **updates,
        "extraction": result,
        "instructions_extracted": result.item_count,
        "reference_date": reference,
        "document_facts": {
            "primary_diagnosis_text": facts.primary_diagnosis_text,
            "admission_date_text": facts.admission_date_text,
            "discharge_date_text": facts.discharge_date_text,
            "admission_date": date_rules.parse_document_date(facts.admission_date_text),
            "discharge_date": reference,
            "attending_clinician_text": facts.attending_clinician_text,
            "department": facts.department,
        },
    }


def _payload_for(item: ExtractedItem) -> dict[str, Any]:
    for attr in ("medication", "appointment", "test", "warning_sign", "care"):
        detail = getattr(item, attr, None)
        if detail is not None:
            return detail.model_dump()
    return {}


def _date_text_for(item: ExtractedItem) -> str | None:
    if item.date_text:
        return item.date_text
    for attr in ("appointment", "test", "care"):
        detail = getattr(item, attr, None)
        if detail is not None and getattr(detail, "date_text", None):
            return detail.date_text
    return None


def node_safety_gate(state: PipelineState) -> dict[str, Any]:
    """Deterministic gate. Decides safe vs. needs-review for every item."""
    if state.get("status") == RunStatus.FAILED.value:
        return {}

    result: ExtractionResult = state["extraction"]  # type: ignore[assignment]
    document_text = state["document_text"]
    section_map = state.get("section_map") or []
    reference = state.get("reference_date")

    drafts: list[InstructionDraft] = []
    safe_count = 0
    flagged_count = 0
    heading_count = 0

    for item in result.items:
        date_text = _date_text_for(item)
        resolution = date_rules.resolve(date_text, reference_date=reference)

        gate = safety_gate.evaluate(
            item,
            document_text=document_text,
            resolution=resolution,
            siblings=result.items,
        )

        if gate.is_structural_heading:
            heading_count += 1
            continue

        # Locate the quote so the evidence inspector can show page/section.
        span = gate.evidence_span
        section_label = item.evidence.section_label
        page_number = item.evidence.page_number
        if span is not None:
            located = section_for_offset(section_map, span[0])
            if located:
                section_label = section_label or located.get("section")
                page_number = page_number or located.get("page")
        else:
            # A page number we cannot confirm is dropped rather than guessed.
            page_number = page_number if span is not None else None

        drafts.append(
            InstructionDraft(
                item=item,
                resolved_date=resolution.resolved_date,
                resolved_time=resolution.resolved_time,
                date_method=resolution.method.value,
                date_note=resolution.note,
                original_date_text=resolution.original_text,
                is_safe=gate.is_safe,
                review_reason=gate.review_reason,
                reason_codes=gate.reason_codes,
                triggered_rule=gate.triggered_rules or None,
                evidence_status=gate.evidence_status.value,
                evidence_note=gate.evidence_note,
                evidence_span=span,
                section_label=section_label,
                page_number=page_number,
                payload=_payload_for(item),
            )
        )
        if gate.is_safe:
            safe_count += 1
        else:
            flagged_count += 1

    return {
        **_mark(state, RunStage.SAFETY_GATE),
        "drafts": drafts,
        "instructions_safe": safe_count,
        "instructions_flagged": flagged_count,
        "headings_filtered": heading_count,
    }


def node_coordinate(state: PipelineState) -> dict[str, Any]:
    """Assign stable dedupe keys. Task rows themselves are written by the service."""
    if state.get("status") == RunStatus.FAILED.value:
        return {}

    drafts: list[InstructionDraft] = state.get("drafts") or []
    seen: dict[str, int] = {}
    for draft in drafts:
        item = draft.item
        base_parts = [
            item.instruction_type,
            (draft.payload.get("drug_name") or draft.payload.get("test_name") or item.title),
            str(draft.payload.get("dose_text") or ""),
            draft.resolved_date.isoformat() if draft.resolved_date else "",
        ]
        key_source = "|".join(p.strip().lower() for p in base_parts if p)
        count = seen.get(key_source, 0)
        seen[key_source] = count + 1
        suffix = f"#{count}" if count else ""
        draft.dedupe_key = f"{abs(hash(key_source)) % (10**12):012d}{suffix}"[:100]

    return {**_mark(state, RunStage.COORDINATE)}


def node_language(state: PipelineState) -> dict[str, Any]:
    """Produce patient-friendly text alongside the untouched original."""
    if state.get("status") == RunStatus.FAILED.value:
        return {}

    drafts: list[InstructionDraft] = state.get("drafts") or []
    for draft in drafts:
        try:
            simplified = simplify_instruction(
                instruction_type=draft.item.instruction_type,
                original_text=draft.item.raw_text,
                payload=draft.payload,
                resolved_date_text=(
                    draft.resolved_date.strftime("%d %b %Y") if draft.resolved_date else None
                ),
            )
            draft.simplified = simplified.texts
            draft.simplification_engine = simplified.engine
        except Exception:  # noqa: BLE001
            # A failed rewrite must never block the plan; the original stands.
            draft.simplified = {"en": draft.item.raw_text}
            draft.simplification_engine = "original_only"

    return {**_mark(state, RunStage.LANGUAGE)}


def node_done(state: PipelineState) -> dict[str, Any]:
    flagged = state.get("instructions_flagged", 0)
    status = (
        RunStatus.COMPLETED_WITH_REVIEW.value if flagged else RunStatus.COMPLETED.value
    )
    return {
        **_mark(state, RunStage.DONE),
        "status": status,
        "finished_at": datetime.now(timezone.utc).replace(tzinfo=None),
    }


def node_fail(state: PipelineState) -> dict[str, Any]:
    if state.get("finished_at") is None:
        return {"finished_at": datetime.now(timezone.utc).replace(tzinfo=None)}
    return {}


# --- Graph assembly --------------------------------------------------------


def _route(state: PipelineState) -> str:
    return "fail" if state.get("status") == RunStatus.FAILED.value else "continue"


def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("ingest", node_ingest)
    graph.add_node("extract", node_extract)
    graph.add_node("validate", node_validate)
    graph.add_node("safety_gate", node_safety_gate)
    graph.add_node("coordinate", node_coordinate)
    graph.add_node("language", node_language)
    graph.add_node("done", node_done)
    graph.add_node("fail", node_fail)

    graph.set_entry_point("ingest")
    for src, dst in [
        ("ingest", "extract"),
        ("extract", "validate"),
        ("validate", "safety_gate"),
        ("safety_gate", "coordinate"),
        ("coordinate", "language"),
        ("language", "done"),
    ]:
        graph.add_conditional_edges(src, _route, {"continue": dst, "fail": "fail"})

    graph.add_edge("done", END)
    graph.add_edge("fail", END)
    return graph.compile()


_compiled = None


def get_pipeline():
    global _compiled
    if _compiled is None:
        _compiled = build_graph()
    return _compiled


def run_pipeline(state: PipelineState) -> PipelineState:
    """Execute the graph and return the final state."""
    return get_pipeline().invoke(state)
