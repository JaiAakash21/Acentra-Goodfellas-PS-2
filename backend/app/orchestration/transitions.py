"""The ONE place task-state legality is defined. No other module may decide transitions."""
from app.errors import InvalidTransition

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "INGEST": {"VALIDATING", "NEEDS_REVIEW"},
    "VALIDATING": {"APPROVED", "NEEDS_REVIEW"},
    "NEEDS_REVIEW": {"APPROVED", "REJECTED", "ESCALATED"},
    "APPROVED": {"ACTIVE"},
    "ACTIVE": {"COMPLETED", "NEEDS_REVIEW"},
    "COMPLETED": set(),
    "REJECTED": set(),
    # REJECTED added vs. the brief: a reviewer must be able to reject an escalated item.
    "ESCALATED": {"NEEDS_REVIEW", "APPROVED", "REJECTED"},
}

TERMINAL = {"COMPLETED", "REJECTED"}
HOLD_STATES = {"NEEDS_REVIEW", "ESCALATED"}
PATIENT_VISIBLE = {"ACTIVE", "COMPLETED"}  # nothing unreviewed is ever shown as a patient action


def can_transition(frm: str, to: str) -> bool:
    return to in ALLOWED_TRANSITIONS.get(frm, set())


def validate_transition(frm: str, to: str) -> None:
    if frm not in ALLOWED_TRANSITIONS:
        raise InvalidTransition(f"Unknown task status '{frm}'.")
    if to not in ALLOWED_TRANSITIONS:
        raise InvalidTransition(f"Unknown task status '{to}'.")
    if not can_transition(frm, to):
        raise InvalidTransition(f"{frm} cannot transition to {to}.")
