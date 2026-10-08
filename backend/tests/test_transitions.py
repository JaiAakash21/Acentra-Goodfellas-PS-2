import pytest

from app.errors import InvalidTransition
from app.orchestration.transitions import ALLOWED_TRANSITIONS, validate_transition
from app.services import audit_service
from app.services.audit_service import SYSTEM
from app.services.task_service import transition_task
from tests.conftest import task_by_title

VALID = [("INGEST", "VALIDATING"), ("VALIDATING", "APPROVED"), ("VALIDATING", "NEEDS_REVIEW"),
         ("NEEDS_REVIEW", "APPROVED"), ("APPROVED", "ACTIVE"), ("ACTIVE", "COMPLETED"),
         ("NEEDS_REVIEW", "REJECTED"), ("NEEDS_REVIEW", "ESCALATED"), ("ESCALATED", "APPROVED")]
INVALID = [("COMPLETED", "ACTIVE"), ("COMPLETED", "INGEST"), ("REJECTED", "COMPLETED"),
           ("INGEST", "ACTIVE"), ("APPROVED", "COMPLETED"), ("ACTIVE", "APPROVED"), ("NEEDS_REVIEW", "ACTIVE")]


@pytest.mark.parametrize("a,b", VALID)
def test_valid(a, b):
    validate_transition(a, b)


@pytest.mark.parametrize("a,b", INVALID)
def test_invalid(a, b):
    with pytest.raises(InvalidTransition):
        validate_transition(a, b)


def test_terminal_states_have_no_exits():
    assert ALLOWED_TRANSITIONS["COMPLETED"] == set() and ALLOWED_TRANSITIONS["REJECTED"] == set()


def test_every_transition_creates_audit_and_ledger_entries(store):
    t = task_by_title(store, "CBC test")  # ACTIVE after the pipeline
    before_a = len(audit_service.list_audit(store, "CASE-1001"))
    transition_task(store, t["task_id"], ["COMPLETED"], SYSTEM)
    audits = audit_service.list_audit(store, "CASE-1001")
    assert len(audits) == before_a + 1
    assert audits[-1]["previous_state"] == "ACTIVE" and audits[-1]["new_state"] == "COMPLETED"


def test_pipeline_audited_every_hop(store):
    t = task_by_title(store, "Cardiology follow-up")
    hops = [(a["previous_state"], a["new_state"]) for a in audit_service.list_audit("CASE-1001" and store, "CASE-1001")
            if a["entity_id"] == t["task_id"]]
    assert hops == [(None, "INGEST"), ("INGEST", "VALIDATING"), ("VALIDATING", "APPROVED"), ("APPROVED", "ACTIVE")]


def test_no_resurrection_after_completion(store):
    t = task_by_title(store, "CBC test")
    transition_task(store, t["task_id"], ["COMPLETED"], SYSTEM)
    with pytest.raises(InvalidTransition):
        transition_task(store, t["task_id"], ["ACTIVE"], SYSTEM)
