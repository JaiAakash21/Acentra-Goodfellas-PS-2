from __future__ import annotations

from app.errors import Forbidden, NotFound

STAFF = {"COORDINATOR", "REVIEWER", "ADMIN"}


def require_roles(user: dict, *roles: str) -> None:
    if user["role"] not in roles:
        raise Forbidden(f"Role {user['role']} is not allowed to perform this action.")


def can_access_case(store, user: dict, case: dict) -> bool:
    role = user["role"]
    if role == "ADMIN":
        return True
    if role == "PATIENT":
        return case["patient_id"] == user["user_id"]
    if role == "COORDINATOR":
        return case.get("coordinator_id") == user["user_id"]
    if role == "REVIEWER":  # only cases that have items in the review queue
        return bool(store.list("reviews", {"case_id": case["case_id"]}))
    return False


def get_case_for(store, user: dict, case_id: str) -> dict:
    case = store.get(f"cases/{case_id}")
    if case is None:
        raise NotFound(f"Case {case_id} not found.")
    if not can_access_case(store, user, case):
        # 403 (not 404) is fine here: IDs are unguessable and the demo benefits from clear errors.
        raise Forbidden("You do not have access to this case.")
    return case


PATIENT_HIDDEN_TASK_FIELDS = {"lint_status", "safety_status", "integrity_status", "reason_codes", "review_id"}


def task_view(user: dict, task: dict) -> dict:
    if user["role"] != "PATIENT":
        return task
    return {k: v for k, v in task.items() if k not in PATIENT_HIDDEN_TASK_FIELDS}
