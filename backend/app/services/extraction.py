"""Demo rule-based extractor + patient rewrite.

Stand-in for Member 2's LLM extractor: same output contract (InstructionCandidate), so the real
extractor can replace `extract_from_text` or POST candidates directly to /cases/{id}/extract.
Only lines under instruction-bearing sections are read; diagnoses/hospital course are ignored.
"""
from __future__ import annotations

import re
from datetime import date

from app.models.enums import DateType, InstructionType
from app.schemas.instruction import InstructionCandidate, Medication, Source
from app.services.gates import VAGUE_TIMING, AS_NEEDED, detect_injection

SECTION_OK = re.compile(r"medic|follow|plan|instruction|warning|test|referral|care|advice", re.I)
PAGE_RE = re.compile(r"^\s*\[page\s+(\d+)\]\s*$", re.I)
DOSE_RE = re.compile(r"(\d+(?:\.\d+)?)\s?(mg|mcg|g|ml|units?|tablets?|capsules?)\b", re.I)
FREQ_RE = re.compile(
    r"\b(once daily|twice daily|three times (?:a day|daily)|\d+ times (?:a day|daily)|every \d+ hours?|"
    r"at bedtime|daily|as needed)\b", re.I)
DUR_RE = re.compile(r"\bfor (\d+ (?:day|week|month)s?)\b", re.I)
REL_RE = re.compile(r"\b(?:within|in|after)\s+(\d+)\s+(day|week)s?\b", re.I)
ABS_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
TEST_RE = re.compile(r"\b(CBC|complete blood count|ECG|EKG|X-ray|MRI|CT scan|HbA1c|lipid profile|blood test|urine test)\b", re.I)

FRIENDLY = [(r"\btwice daily\b", "two times a day"), (r"\bonce daily\b", "one time a day"),
            (r"\bthree times daily\b", "three times a day")]


def _timing(text: str):
    m = REL_RE.search(text)
    if m:
        n = int(m.group(1)) * (7 if m.group(2).lower() == "week" else 1)
        return DateType.RELATIVE, n, None
    a = ABS_RE.search(text)
    if a:
        try:
            return DateType.ABSOLUTE, None, date.fromisoformat(a.group(1))
        except ValueError:
            pass
    if VAGUE_TIMING.search(text):
        return DateType.AMBIGUOUS, None, None
    return DateType.NONE, None, None


def _classify(text: str, section: str) -> InstructionType:
    s, t = section.lower(), text.lower()
    if "medic" in s:
        return InstructionType.MEDICATION
    if "warning" in s:
        return InstructionType.WARNING_SIGN
    if "referral" in t:
        return InstructionType.REFERRAL
    if TEST_RE.search(text) or re.search(r"\b(test|scan|lab)\b", t):
        return InstructionType.TEST
    if re.search(r"follow[- ]?up", t) or "appointment" in t:
        return InstructionType.APPOINTMENT
    if DOSE_RE.search(text) or re.search(r"\b(take|continue)\b.*\b(medicine|tablet|capsule)\b", t):
        return InstructionType.MEDICATION
    if re.search(r"\b(seek|emergency|call|chest pain|fever)\b", t):
        return InstructionType.WARNING_SIGN
    return InstructionType.CARE_INSTRUCTION


def rewrite_for_patient(c_type: InstructionType, text: str, title: str) -> str:
    out = text
    for pat, rep in FRIENDLY:
        out = re.sub(pat, rep, out, flags=re.I)
    if c_type == InstructionType.APPOINTMENT:
        m = re.match(r"follow[- ]?up with (?:the )?(.+?) (within .+?)\.?$", text.strip(), re.I)
        if m:
            return f"Schedule your {m.group(1).strip().lower()} follow-up {m.group(2)}."
    return out


def _build(text: str, section: str, page: int, line_no: int) -> InstructionCandidate:
    t = _classify(text, section)
    dt, rel, due = _timing(text)
    med, title = None, text.rstrip(".")[:80]
    complete = True

    if t == InstructionType.MEDICATION:
        dose = DOSE_RE.search(text)
        freq = FREQ_RE.search(text)
        dur = DUR_RE.search(text)
        nm = re.search(r"\b(?:take|continue|start|use)\s+(.+?)(?=\s+\d|\s+as needed|\s+(?:once|twice|three|daily|every|at)\b|[.,;]|$)",
                       text, re.I)
        name = nm.group(1).strip() if nm else None
        med = Medication(name=name, dose=dose.group(0) if dose else None,
                         frequency=freq.group(1).lower() if freq else None,
                         duration=dur.group(1) if dur else None)
        title = " ".join(x for x in [(name or "Medication").title(), med.dose] if x)
        complete = bool(name and dose and freq)
    elif t == InstructionType.APPOINTMENT:
        m = re.search(r"follow[- ]?up with (?:the )?(.+?)(?: (?:within|in|after|on|soon|shortly|later)\b|[.,]|$)", text, re.I)
        title = f"{m.group(1).strip().title()} follow-up" if m else "Follow-up appointment"
        complete = dt in (DateType.RELATIVE, DateType.ABSOLUTE)
    elif t == InstructionType.TEST:
        m = TEST_RE.search(text)
        if m:
            w = m.group(1)
            title = (w.upper() if w.isupper() or len(w) <= 4 else w.title()) + (" test" if "test" not in w.lower() else "")
        complete = dt in (DateType.RELATIVE, DateType.ABSOLUTE)
    elif t == InstructionType.REFERRAL:
        m = re.search(r"(\w+(?: \w+)?) referral", text, re.I)
        title = f"{m.group(1).strip().title()} referral" if m else "Referral"
        complete = dt != DateType.AMBIGUOUS
    elif t == InstructionType.WARNING_SIGN:
        title = "Warning signs - when to seek care"
    if AS_NEEDED.search(text) and t == InstructionType.MEDICATION and not (med and med.dose):
        complete = False

    return InstructionCandidate(
        type=t, title=title, original_text=text,
        patient_friendly_text=rewrite_for_patient(t, text, title),
        source=Source(page=page, section=section, line_start=line_no, line_end=line_no, text=text),
        date_type=dt, relative_days=rel, due_date=due, medication=med,
        confidence=0.95 if complete else 0.6,
    )


def extract_from_text(text: str) -> tuple[list[InstructionCandidate], list[dict]]:
    """Returns (candidates, flagged_untrusted_lines). Lines are DATA; nothing in them is executed."""
    out: list[InstructionCandidate] = []
    flagged: list[dict] = []
    page, section = 1, None
    for i, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        pm = PAGE_RE.match(line)
        if pm:
            page = int(pm.group(1))
            continue
        if line.startswith("#"):
            section = line.lstrip("#").strip()
            continue
        if detect_injection(line):
            flagged.append({"line": i, "page": page, "code": "UNTRUSTED_CONTENT"})
            continue
        if section is None or not SECTION_OK.search(section):
            continue  # diagnosis / hospital course / unknown sections are never turned into tasks
        out.append(_build(line.lstrip("-*• ").strip(), section, page, i))
    return out, flagged
