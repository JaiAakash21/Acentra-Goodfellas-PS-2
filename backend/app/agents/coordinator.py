"""Task and timeline coordinator.

Turns instructions into `care_tasks`. The one hard rule: a task may only be
created from an instruction the deterministic gate marked safe, or one a human
reviewer explicitly approved. Headings and warning signs never become tasks —
warning signs are shown as a banner, not a to-do.

Recurrence is derived only from frequency wording that is actually present. If
the document never says how often, there is no schedule and the item does not
reach a patient as a recurring reminder.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date, time, timedelta

from app.models.enums import (
    InstructionType,
    RecurrenceRule,
    TaskPriority,
    TaskType,
)

# Default clock times for a given number of doses per day. These are display
# slots so a patient can tick off each dose; they are never presented as a
# clinical instruction and are overridden whenever the document states timing.
DEFAULT_SLOTS: dict[int, list[str]] = {
    1: ["09:00"],
    2: ["09:00", "21:00"],
    3: ["08:00", "14:00", "20:00"],
    4: ["06:00", "12:00", "18:00", "22:00"],
}

FREQUENCY_TO_RECURRENCE: list[tuple[re.Pattern[str], RecurrenceRule, int]] = [
    (re.compile(r"\bfour\s+times\s+(?:a\s+|per\s+)?day|\bqid\b", re.I), RecurrenceRule.FOUR_TIMES_DAILY, 4),
    (re.compile(r"\b(thrice\s+(?:a\s+|per\s+)?daily|three\s+times\s+(?:a\s+|per\s+)?day|tds|tid)\b", re.I), RecurrenceRule.THRICE_DAILY, 3),
    (re.compile(r"\b(twice\s+(?:a\s+|per\s+)?daily|twice\s+(?:a\s+)?day|bd|bid)\b", re.I), RecurrenceRule.TWICE_DAILY, 2),
    (re.compile(r"\b(once\s+(?:a\s+|per\s+)?daily|once\s+(?:a\s+)?day|every\s+day|daily|od|hs|at\s+bedtime)\b", re.I), RecurrenceRule.DAILY, 1),
    (re.compile(r"\b(every\s+other\s+day|alternate\s+days?)\b", re.I), RecurrenceRule.EVERY_OTHER_DAY, 1),
    (re.compile(r"\b(weekly|once\s+a\s+week|every\s+week)\b", re.I), RecurrenceRule.WEEKLY, 1),
]

EVERY_N_HOURS_RE = re.compile(r"\bevery\s+(\d{1,2})\s*(?:hours?|hrs?|h)\b", re.I)

DURATION_RE = re.compile(r"\b(\d{1,3})\s*(day|days|week|weeks|month|months)\b", re.I)
LIFELONG_RE = re.compile(r"\b(lifelong|life\s*long|indefinitely|ongoing|continue\s+long\s+term)\b", re.I)

TIMING_SLOT_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.I)

INSTRUCTION_TO_TASK: dict[str, TaskType] = {
    "MEDICATION": TaskType.MEDICATION,
    "APPOINTMENT": TaskType.APPOINTMENT,
    "REFERRAL": TaskType.REFERRAL,
    "TEST": TaskType.TEST,
    "WOUND_CARE": TaskType.WOUND_CARE,
    "REHABILITATION": TaskType.REHABILITATION,
    "DIET": TaskType.DIET,
    "ACTIVITY": TaskType.ACTIVITY,
    "GENERAL_CARE": TaskType.GENERAL_CARE,
}

# Warning signs are surfaced as an emergency banner, never as a checkbox.
NON_TASK_TYPES = {"WARNING_SIGN"}

PRIORITY_BY_TYPE: dict[TaskType, TaskPriority] = {
    TaskType.MEDICATION: TaskPriority.HIGH,
    TaskType.APPOINTMENT: TaskPriority.HIGH,
    TaskType.TEST: TaskPriority.NORMAL,
    TaskType.REFERRAL: TaskPriority.NORMAL,
    TaskType.WOUND_CARE: TaskPriority.HIGH,
    TaskType.REHABILITATION: TaskPriority.NORMAL,
    TaskType.DIET: TaskPriority.LOW,
    TaskType.ACTIVITY: TaskPriority.LOW,
    TaskType.GENERAL_CARE: TaskPriority.NORMAL,
}


@dataclass
class TaskPlan:
    task_type: TaskType
    title: str
    description: str
    due_date: date | None
    due_time: time | None
    recurrence: RecurrenceRule
    recurrence_start_date: date | None
    recurrence_end_date: date | None
    occurrence_slots: list[str] | None
    priority: TaskPriority
    dedupe_key: str


def parse_duration_days(duration_text: str | None) -> int | None:
    """Days a course runs for. Returns None when the document does not say."""
    if not duration_text:
        return None
    if LIFELONG_RE.search(duration_text):
        return None
    m = DURATION_RE.search(duration_text)
    if not m:
        return None
    amount = int(m.group(1))
    unit = m.group(2).lower().rstrip("s")
    if amount <= 0 or amount > 400:
        return None
    return {"day": amount, "week": amount * 7, "month": amount * 30}[unit]


def derive_recurrence(
    frequency_text: str | None, timing_text: str | None
) -> tuple[RecurrenceRule, list[str] | None]:
    """Map stated frequency to a recurrence rule and per-day slots."""
    if not frequency_text:
        return RecurrenceRule.NONE, None

    doses_per_day = 0
    rule = RecurrenceRule.NONE

    hours = EVERY_N_HOURS_RE.search(frequency_text)
    if hours:
        interval = int(hours.group(1))
        if interval > 0:
            per_day = max(1, min(4, round(24 / interval)))
            rule = {
                1: RecurrenceRule.DAILY,
                2: RecurrenceRule.TWICE_DAILY,
                3: RecurrenceRule.THRICE_DAILY,
                4: RecurrenceRule.FOUR_TIMES_DAILY,
            }[per_day]
            doses_per_day = per_day
    else:
        for pattern, candidate, per_day in FREQUENCY_TO_RECURRENCE:
            if pattern.search(frequency_text):
                rule = candidate
                doses_per_day = per_day
                break

    if rule == RecurrenceRule.NONE:
        return RecurrenceRule.NONE, None

    # An explicitly stated clock time always wins over a default slot.
    explicit = TIMING_SLOT_RE.search(timing_text or "") or TIMING_SLOT_RE.search(
        frequency_text or ""
    )
    if explicit and doses_per_day == 1:
        hour = int(explicit.group(1)) % 12
        minute = int(explicit.group(2) or 0)
        if explicit.group(3).lower() == "pm":
            hour += 12
        return rule, [f"{hour:02d}:{minute:02d}"]

    if rule == RecurrenceRule.DAILY and timing_text:
        lowered = timing_text.lower()
        if "bedtime" in lowered or "night" in lowered:
            return rule, ["21:00"]
        if "morning" in lowered:
            return rule, ["08:00"]

    slots = DEFAULT_SLOTS.get(doses_per_day)
    return rule, list(slots) if slots else None


def _dedupe_key(parts: list[str]) -> str:
    joined = "|".join(p.strip().lower() for p in parts if p)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:40]


def _shorten(text: str, limit: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rsplit(" ", 1)[0] + "…"


def build_task_plan(
    *,
    instruction_type: InstructionType | str,
    title: str,
    raw_text: str,
    payload: dict,
    resolved_date: date | None,
    resolved_time: time | None,
    reference_date: date | None,
    timezone: str = "Asia/Kolkata",
) -> TaskPlan | None:
    """Turn one approved instruction into a task plan, or None if it isn't one."""
    kind = (
        instruction_type.value
        if isinstance(instruction_type, InstructionType)
        else str(instruction_type)
    )
    if kind in NON_TASK_TYPES:
        return None

    task_type = INSTRUCTION_TO_TASK.get(kind)
    if task_type is None:
        return None

    recurrence = RecurrenceRule.NONE
    slots: list[str] | None = None
    start: date | None = None
    end: date | None = None
    due_date = resolved_date
    due_time = resolved_time

    if task_type == TaskType.MEDICATION:
        recurrence, slots = derive_recurrence(
            payload.get("frequency_text"), payload.get("timing_text")
        )
        if recurrence != RecurrenceRule.NONE:
            start = resolved_date or reference_date
            days = parse_duration_days(payload.get("duration_text"))
            if start is not None and days:
                end = start + timedelta(days=days - 1)
            # A course with no stated duration has an open end; the UI shows it
            # as ongoing rather than inventing a stop date.
            due_date = start
            due_time = None
    elif task_type in {TaskType.WOUND_CARE, TaskType.REHABILITATION}:
        recurrence, slots = derive_recurrence(payload.get("frequency_text"), None)
        if recurrence != RecurrenceRule.NONE:
            start = resolved_date or reference_date
            days = parse_duration_days(payload.get("duration_text"))
            if start is not None and days:
                end = start + timedelta(days=days - 1)
            due_date = start

    descriptor_parts = [kind, title]
    if task_type == TaskType.MEDICATION:
        descriptor_parts.append(str(payload.get("drug_name") or ""))
        descriptor_parts.append(str(payload.get("dose_text") or ""))
    elif task_type == TaskType.TEST:
        descriptor_parts.append(str(payload.get("test_name") or ""))
    elif task_type in {TaskType.APPOINTMENT, TaskType.REFERRAL}:
        descriptor_parts.append(str(payload.get("specialty_text") or ""))
    descriptor_parts.append(resolved_date.isoformat() if resolved_date else "")

    return TaskPlan(
        task_type=task_type,
        title=_shorten(title, 240),
        description=_shorten(raw_text, 4000),
        due_date=due_date,
        due_time=due_time,
        recurrence=recurrence,
        recurrence_start_date=start,
        recurrence_end_date=end,
        occurrence_slots=slots,
        priority=PRIORITY_BY_TYPE.get(task_type, TaskPriority.NORMAL),
        dedupe_key=_dedupe_key(descriptor_parts),
    )


# --- Occurrence expansion --------------------------------------------------


def occurrence_dates(
    *,
    recurrence: RecurrenceRule,
    start: date | None,
    end: date | None,
    due_date: date | None,
    window_start: date,
    window_end: date,
) -> list[date]:
    """Dates a task falls on inside a window. Pure function, no I/O."""
    if recurrence == RecurrenceRule.NONE:
        if due_date and window_start <= due_date <= window_end:
            return [due_date]
        return []

    if start is None:
        return []

    effective_start = max(start, window_start)
    # An open-ended course is only expanded as far as the requested window.
    effective_end = min(end, window_end) if end else window_end
    if effective_start > effective_end:
        return []

    step = {
        RecurrenceRule.DAILY: 1,
        RecurrenceRule.TWICE_DAILY: 1,
        RecurrenceRule.THRICE_DAILY: 1,
        RecurrenceRule.FOUR_TIMES_DAILY: 1,
        RecurrenceRule.EVERY_OTHER_DAY: 2,
        RecurrenceRule.WEEKLY: 7,
    }.get(recurrence, 1)

    out: list[date] = []
    if step == 1:
        current = effective_start
        while current <= effective_end:
            out.append(current)
            current += timedelta(days=1)
        return out

    # For strided rules the phase is anchored to the real start date.
    offset_days = (effective_start - start).days
    aligned = effective_start + timedelta(days=(-offset_days) % step)
    current = aligned
    while current <= effective_end:
        out.append(current)
        current += timedelta(days=step)
    return out


def occurrence_key(day: date, slot_index: int) -> str:
    """Stable id for one dated occurrence.

    The separator is URL-safe on purpose: this value travels in a path
    segment, and a "#" there would be parsed as a fragment and silently
    truncate the request.
    """
    return f"{day.isoformat()}_{slot_index}"


def slots_for(task_slots: list[str] | None) -> list[str | None]:
    """Per-day slot list; a task with no stated timing has one unslotted item."""
    if not task_slots:
        return [None]
    return list(task_slots)
