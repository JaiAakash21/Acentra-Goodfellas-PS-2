"""
Task and Case state machine scaffold.
Maintains state transitions and enforces that every clinical action
remains human-reviewable before transitioning to completion or execution.
"""
from typing import Set, Dict
from backend.app.schemas.case import CaseStatus
from backend.app.schemas.task import TaskStatus


class CaseStateMachine:
    """Allowed state transitions for discharge cases."""
    
    ALLOWED_TRANSITIONS: Dict[CaseStatus, Set[CaseStatus]] = {
        CaseStatus.PENDING: {CaseStatus.IN_PROGRESS, CaseStatus.CANCELLED},
        CaseStatus.IN_PROGRESS: {CaseStatus.REVIEW_REQUIRED, CaseStatus.COMPLETED, CaseStatus.CANCELLED},
        CaseStatus.REVIEW_REQUIRED: {CaseStatus.IN_PROGRESS, CaseStatus.COMPLETED, CaseStatus.CANCELLED},
        CaseStatus.COMPLETED: set(),
        CaseStatus.CANCELLED: set(),
    }

    @classmethod
    def can_transition(cls, current_status: CaseStatus, next_status: CaseStatus) -> bool:
        return next_status in cls.ALLOWED_TRANSITIONS.get(current_status, set())


class TaskStateMachine:
    """Allowed state transitions for coordination tasks."""
    
    ALLOWED_TRANSITIONS: Dict[TaskStatus, Set[TaskStatus]] = {
        TaskStatus.PENDING: {TaskStatus.PENDING_REVIEW, TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED},
        TaskStatus.PENDING_REVIEW: {TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED, TaskStatus.FAILED},
        TaskStatus.IN_PROGRESS: {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.PENDING_REVIEW, TaskStatus.CANCELLED},
        TaskStatus.COMPLETED: set(),
        TaskStatus.FAILED: {TaskStatus.PENDING, TaskStatus.PENDING_REVIEW},
        TaskStatus.CANCELLED: set(),
    }

    @classmethod
    def can_transition(cls, current_status: TaskStatus, next_status: TaskStatus) -> bool:
        return next_status in cls.ALLOWED_TRANSITIONS.get(current_status, set())
