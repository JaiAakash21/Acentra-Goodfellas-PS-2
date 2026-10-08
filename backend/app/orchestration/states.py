"""Pipeline state carried through the graph nodes."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.schemas.instruction import InstructionCandidate
from app.services.audit_service import Actor


@dataclass
class Item:
    candidate: InstructionCandidate
    instruction_id: str = ""
    task_id: str | None = None
    lint: Any = None
    safety: str = "SAFE"
    integrity: Any = None
    route: str = "SAFE"  # SAFE | REVIEW | NO_TASK
    reason_codes: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    patient_text: str = ""
    provider_matches: list[dict] = field(default_factory=list)
    review_id: str | None = None
    extractor: str = "rule-based-demo"


@dataclass
class PipelineState:
    case: dict
    actor: Actor
    text: str | None = None
    supplied: list[InstructionCandidate] | None = None
    items: list[Item] = field(default_factory=list)
    flagged: list[dict] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)
    paused: bool = False
