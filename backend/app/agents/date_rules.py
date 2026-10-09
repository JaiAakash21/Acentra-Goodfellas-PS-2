"""Deterministic date resolution.

Resolution order, strictly:

1. An explicit calendar date written in the instruction.
2. A date inherited from a clearly scoped dated section.
3. An unambiguous relative offset ("in 2 weeks") measured from an **explicit**
   reference date taken from the document — normally the stated discharge date.
4. Otherwise: unresolved, and the item goes to human review.

The ingestion timestamp is never used as a reference date, and there is no
fallback date anywhere in this module. "Soon", "as advised" and similar are
recognised as vague and deliberately left unresolved.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from app.models.enums import DateResolutionMethod

_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}

ISO_RE = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
DMY_RE = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\b")
DAY_MONTH_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?\s*,?\s*(\d{4})?\b"
)
MONTH_DAY_RE = re.compile(
    r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*(\d{4})?\b"
)
RELATIVE_RE = re.compile(
    r"\b(?:in|after|within)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve)\s*[-–]?\s*(day|days|week|weeks|month|months)\b",
    re.IGNORECASE,
)
TOMORROW_RE = re.compile(r"\btomorrow\b", re.IGNORECASE)
TODAY_RE = re.compile(r"\b(today|same\s+day|on\s+discharge|at\s+discharge)\b", re.IGNORECASE)
VAGUE_RE = re.compile(
    r"\b(soon|shortly|in\s+due\s+course|as\s+advised|as\s+directed|as\s+needed|"
    r"when\s+convenient|periodically|regularly|if\s+required|sos|prn|asap|later|"
    r"next\s+visit|follow\s+up\s+later)\b",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.IGNORECASE)
TIME_24_RE = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")

# "within 2 weeks" states a window, not a day. We resolve to the end of the
# window and record that choice so a reviewer can see what happened.
WINDOW_RE = re.compile(r"\bwithin\b", re.IGNORECASE)


@dataclass
class DateResolution:
    resolved_date: date | None
    resolved_time: time | None
    method: DateResolutionMethod
    original_text: str | None
    note: str | None
    is_vague: bool = False
    is_ambiguous: bool = False

    @property
    def resolved(self) -> bool:
        return self.resolved_date is not None


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_explicit_date(text: str, *, reference: date | None = None) -> tuple[date | None, bool, str | None]:
    """Parse a calendar date. Returns (date, is_ambiguous, note)."""
    if not text:
        return None, False, None

    m = ISO_RE.search(text)
    if m:
        d = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return d, False, None if d else "Date components are out of range."

    m = DMY_RE.search(text)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        # Day-first is the Indian convention this deployment targets. If both
        # numbers could be a month, that is genuinely ambiguous and we say so.
        if a > 12 and b <= 12:
            return _safe_date(y, b, a), False, None
        if b > 12 and a <= 12:
            return _safe_date(y, a, b), False, "Interpreted as month/day."
        if a <= 12 and b <= 12 and a != b:
            # Both halves could be the month. Rather than silently picking one
            # and hoping, we resolve nothing and let a reviewer assign the date.
            return None, True, (
                f"The numeric date '{m.group(0)}' could be read as day/month or "
                "month/day. No date has been assumed; a reviewer must confirm it."
            )
        return _safe_date(y, b, a), False, None

    m = DAY_MONTH_RE.search(text)
    if m:
        month = _MONTHS.get(m.group(2).lower())
        if month:
            year = int(m.group(3)) if m.group(3) else None
            if year is None:
                if reference is None:
                    return None, True, "Year not stated and no reference date available."
                year = reference.year
                candidate = _safe_date(year, month, int(m.group(1)))
                if candidate and candidate < reference:
                    candidate = _safe_date(year + 1, month, int(m.group(1)))
                return candidate, False, "Year inherited from the document's reference date."
            return _safe_date(year, month, int(m.group(1))), False, None

    m = MONTH_DAY_RE.search(text)
    if m:
        month = _MONTHS.get(m.group(1).lower())
        if month:
            year = int(m.group(3)) if m.group(3) else None
            if year is None:
                if reference is None:
                    return None, True, "Year not stated and no reference date available."
                year = reference.year
                candidate = _safe_date(year, month, int(m.group(2)))
                if candidate and candidate < reference:
                    candidate = _safe_date(year + 1, month, int(m.group(2)))
                return candidate, False, "Year inherited from the document's reference date."
            return _safe_date(year, month, int(m.group(2))), False, None

    return None, False, None


def parse_time(text: str) -> time | None:
    if not text:
        return None
    m = TIME_RE.search(text)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        meridiem = m.group(3).lower()
        if hour == 12:
            hour = 0
        if meridiem == "pm":
            hour += 12
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return time(hour, minute)
        return None
    m = TIME_24_RE.search(text)
    if m:
        return time(int(m.group(1)), int(m.group(2)))
    return None


def _relative_offset(text: str) -> tuple[int, str] | None:
    m = RELATIVE_RE.search(text)
    if not m:
        return None
    token = m.group(1).lower()
    amount = _NUMBER_WORDS.get(token, None)
    if amount is None:
        try:
            amount = int(token)
        except ValueError:
            return None
    unit = m.group(2).lower().rstrip("s")
    if amount <= 0 or amount > 400:
        return None
    return amount, unit


def resolve(
    date_text: str | None,
    *,
    reference_date: date | None,
    section_date: date | None = None,
    section_label: str | None = None,
) -> DateResolution:
    """Apply the resolution ladder to one instruction's date wording."""
    text = (date_text or "").strip()

    if not text:
        if section_date is not None:
            return DateResolution(
                resolved_date=section_date,
                resolved_time=None,
                method=DateResolutionMethod.SECTION_INHERITED,
                original_text=None,
                note=f"Date inherited from dated section '{section_label}'.",
            )
        return DateResolution(
            resolved_date=None,
            resolved_time=None,
            method=DateResolutionMethod.UNRESOLVED,
            original_text=None,
            note="No date stated in the source instruction.",
        )

    if VAGUE_RE.search(text) and not RELATIVE_RE.search(text):
        return DateResolution(
            resolved_date=None,
            resolved_time=None,
            method=DateResolutionMethod.UNRESOLVED,
            original_text=text,
            note=(
                f"Timing wording '{text}' is not specific enough to place on a "
                "calendar. A reviewer must assign a date."
            ),
            is_vague=True,
        )

    # 1. Explicit calendar date.
    explicit, ambiguous, note = parse_explicit_date(text, reference=reference_date)
    if explicit is not None:
        return DateResolution(
            resolved_date=explicit,
            resolved_time=parse_time(text),
            method=DateResolutionMethod.EXPLICIT,
            original_text=text,
            note=note or "Explicit date stated in the source instruction.",
            is_ambiguous=ambiguous,
        )
    if ambiguous and note:
        return DateResolution(
            resolved_date=None,
            resolved_time=None,
            method=DateResolutionMethod.UNRESOLVED,
            original_text=text,
            note=note,
            is_ambiguous=True,
        )

    # 3. Relative offset from an explicit reference date.
    offset = _relative_offset(text)
    if offset is not None:
        amount, unit = offset
        if reference_date is None:
            return DateResolution(
                resolved_date=None,
                resolved_time=None,
                method=DateResolutionMethod.UNRESOLVED,
                original_text=text,
                note=(
                    f"'{text}' is relative, but the document states no discharge or "
                    "reference date to measure it from. No date has been assumed."
                ),
            )
        delta = {
            "day": timedelta(days=amount),
            "week": timedelta(weeks=amount),
            "month": timedelta(days=amount * 30),
        }[unit]
        resolved = reference_date + delta
        window_note = (
            " Source says 'within', so the end of the window was used."
            if WINDOW_RE.search(text)
            else ""
        )
        month_note = (
            " Months approximated as 30 days." if unit == "month" else ""
        )
        return DateResolution(
            resolved_date=resolved,
            resolved_time=parse_time(text),
            method=DateResolutionMethod.RELATIVE_FROM_REFERENCE,
            original_text=text,
            note=(
                f"'{text}' resolved from the stated reference date "
                f"{reference_date.isoformat()}.{window_note}{month_note}"
            ),
        )

    if TOMORROW_RE.search(text):
        if reference_date is None:
            return DateResolution(
                None, None, DateResolutionMethod.UNRESOLVED, text,
                "'tomorrow' has no stated reference date to measure from.",
            )
        return DateResolution(
            reference_date + timedelta(days=1),
            parse_time(text),
            DateResolutionMethod.RELATIVE_FROM_REFERENCE,
            text,
            f"'tomorrow' resolved from reference date {reference_date.isoformat()}.",
        )

    if TODAY_RE.search(text):
        if reference_date is None:
            return DateResolution(
                None, None, DateResolutionMethod.UNRESOLVED, text,
                "'on discharge' has no stated discharge date to anchor to.",
            )
        return DateResolution(
            reference_date,
            parse_time(text),
            DateResolutionMethod.RELATIVE_FROM_REFERENCE,
            text,
            f"Anchored to the stated discharge date {reference_date.isoformat()}.",
        )

    # 2. Section-scoped date, if the instruction itself said nothing usable.
    if section_date is not None:
        return DateResolution(
            section_date,
            parse_time(text),
            DateResolutionMethod.SECTION_INHERITED,
            text,
            f"Date inherited from dated section '{section_label}'.",
        )

    return DateResolution(
        resolved_date=None,
        resolved_time=parse_time(text),
        method=DateResolutionMethod.UNRESOLVED,
        original_text=text,
        note=f"Could not resolve '{text}' to a calendar date without assuming one.",
    )


def parse_document_date(text: str | None) -> date | None:
    """Parse a header date such as 'Discharge Date: 2026-09-28'. No fallback."""
    if not text:
        return None
    parsed, ambiguous, _ = parse_explicit_date(text, reference=None)
    if ambiguous:
        return None
    return parsed


def today_in_timezone(tz_name: str) -> date:
    """Current local date for a patient's timezone (used only for 'today' views)."""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo(tz_name)).date()
    except Exception:
        return datetime.utcnow().date()
