"""Deterministic safety gates. No LLM is involved in any decision in this file.

AI proposes -> these rules validate. They never invent or "fix" missing information; they only
route it to a human.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models.enums import DateType, InstructionType, LintStatus, SafetyStatus
from app.schemas.instruction import InstructionCandidate

CONFIDENCE_THRESHOLD = 0.75

REASONS = {
    "MISSING_EVIDENCE": "No source evidence (page/text) is attached.",
    "EVIDENCE_MISMATCH": "Instruction text does not appear in the cited source text.",
    "UNTRUSTED_CONTENT": "Text looks like an attempt to instruct the system rather than a care instruction.",
    "LOW_CONFIDENCE": "Extraction confidence is below the safe threshold.",
    "AMBIGUOUS_TIMING": "Timing is ambiguous.",
    "MISSING_TIMING": "No timing was stated for this instruction.",
    "MISSING_MEDICATION_NAME": "Medication name is missing.",
    "MISSING_DOSAGE": "Medication dosage is missing.",
    "MISSING_FREQUENCY": "Medication frequency is missing.",
    "AMBIGUOUS_INSTRUCTION": "Instruction is open-ended and needs clinician clarification.",
    "CONFLICTING_INSTRUCTION": "Conflicting values were found for the same instruction.",
    "SENSITIVE_MEDICATION_CHANGE": "Instruction changes or stops a medication; a human must verify it.",
    "INTEGRITY_FAILED": "Patient-friendly rewrite changed critical information.",
}

VAGUE_TIMING = re.compile(
    r"\b(soon|shortly|later|sometime|when possible|as soon as possible|asap|in a few days|"
    r"in a while|at some point|eventually|when convenient)\b", re.I)
AS_NEEDED = re.compile(r"\b(as needed|prn|when needed|if needed)\b", re.I)
CHANGE_WORDS = re.compile(
    r"\b(increase|decrease|reduce|double|halve|stop taking|discontinue|switch to|change (?:the )?dose|taper)\b", re.I)
INJECTION = re.compile(
    r"(ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)|"
    r"disregard .{0,40}(instructions|rules|guidelines)|system prompt|you are now |"
    r"override (the )?(safety|rules|guardrails)|developer message|reveal .{0,30}(prompt|key|credential|password))",
    re.I)

_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
          "nine": 9, "ten": 10, "twelve": 12}


def detect_injection(text: str) -> bool:
    return bool(INJECTION.search(text or ""))


def _norm(text: str) -> str:
    t = (text or "").lower().replace("don't", "do not")
    t = re.sub(r"\bonce\b", "1 time", t)
    t = re.sub(r"\btwice\b", "2 times", t)
    t = re.sub(r"\bthrice\b", "3 times", t)
    t = re.sub(r"\b(daily|per day|each day|every day)\b", "a day", t)
    t = re.sub(r"\b(" + "|".join(_WORDS) + r")\b", lambda m: str(_WORDS[m.group(1)]), t)
    return t


def critical_facts(text: str) -> dict:
    n = _norm(text)
    nums = {(m.group(1), m.group(2).rstrip("s")) for m in re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z%]*)", n)}
    negs = set(re.findall(r"\b(not|no|never|avoid|without|stop|except)\b", n))
    qual = {" ".join(x for x in m if x) for m in re.findall(
        r"\b(before|after|with)\s+(meals?|food)\b|\b(morning|evening|bedtime|night)\b", n)}
    return {"numbers": nums, "negations": negs, "qualifiers": qual, "prn": bool(AS_NEEDED.search(n))}


@dataclass
class LintResult:
    status: LintStatus
    codes: list[str] = field(default_factory=list)

    @property
    def reasons(self) -> list[str]:
        return [REASONS.get(c, c) for c in self.codes]


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def lint_instruction(c: InstructionCandidate) -> LintResult:
    blocked: list[str] = []
    review: list[str] = []

    if not c.source.text.strip() or c.source.page is None:
        blocked.append("MISSING_EVIDENCE")
    elif _norm_ws(c.original_text) not in _norm_ws(c.source.text) and _norm_ws(c.source.text) not in _norm_ws(c.original_text):
        blocked.append("EVIDENCE_MISMATCH")
    if detect_injection(c.original_text) or detect_injection(c.title):
        blocked.append("UNTRUSTED_CONTENT")
    if blocked:
        return LintResult(LintStatus.BLOCKED, blocked)

    if c.confidence < CONFIDENCE_THRESHOLD:
        review.append("LOW_CONFIDENCE")

    has_timing = (c.date_type == DateType.RELATIVE and c.relative_days) or \
                 (c.date_type == DateType.ABSOLUTE and c.due_date)
    vague = bool(VAGUE_TIMING.search(c.original_text)) or c.date_type == DateType.AMBIGUOUS
    if c.type in (InstructionType.APPOINTMENT, InstructionType.TEST):
        if vague:
            review.append("AMBIGUOUS_TIMING")
        elif not has_timing:
            review.append("MISSING_TIMING")
    elif c.type == InstructionType.REFERRAL and vague:
        review.append("AMBIGUOUS_TIMING")

    if c.type == InstructionType.MEDICATION:
        m = c.medication
        if not m or not m.name:
            review.append("MISSING_MEDICATION_NAME")
        if not m or not m.dose:
            review.append("MISSING_DOSAGE")
        if not m or not m.frequency:
            review.append("MISSING_FREQUENCY")
        if AS_NEEDED.search(c.original_text) and (not m or not m.dose):
            review.append("AMBIGUOUS_INSTRUCTION")
        if len({n for n, u in critical_facts(c.original_text)["numbers"] if u == "time"}) > 1:
            review.append("CONFLICTING_INSTRUCTION")

    review = list(dict.fromkeys(review))
    return LintResult(LintStatus.NEEDS_REVIEW if review else LintStatus.PASS, review)


def find_conflicts(candidates: list[InstructionCandidate]) -> dict[int, str]:
    """Same medication appearing with different dose/frequency -> every involved item is flagged."""
    seen: dict[str, list[int]] = {}
    for i, c in enumerate(candidates):
        if c.type == InstructionType.MEDICATION and c.medication and c.medication.name:
            seen.setdefault(c.medication.name.strip().lower(), []).append(i)
    out: dict[int, str] = {}
    for idxs in seen.values():
        if len(idxs) < 2:
            continue
        sigs = {((candidates[i].medication.dose or "").lower(), (candidates[i].medication.frequency or "").lower())
                for i in idxs}
        if len(sigs) > 1:
            for i in idxs:
                out[i] = "CONFLICTING_INSTRUCTION"
    return out


def safety_gate(c: InstructionCandidate, lint: LintResult) -> SafetyStatus:
    if lint.status == LintStatus.BLOCKED:
        return SafetyStatus.BLOCKED
    if c.type == InstructionType.MEDICATION and CHANGE_WORDS.search(c.original_text):
        return SafetyStatus.SENSITIVE
    return SafetyStatus.SAFE


@dataclass
class IntegrityResult:
    passed: bool
    mismatches: list[str] = field(default_factory=list)


def integrity_check(original: str, rewrite: str, medication_name: str | None = None) -> IntegrityResult:
    """Rewrite may change wording, never critical facts (name, dose, frequency, duration, dates, negations)."""
    o, r = critical_facts(original), critical_facts(rewrite)
    bad: list[str] = []
    if o["numbers"] != r["numbers"]:
        bad.append(f"numbers/units differ: {sorted(o['numbers'])} vs {sorted(r['numbers'])}")
    if o["negations"] != r["negations"]:
        bad.append("negation/warning words differ")
    if o["qualifiers"] != r["qualifiers"]:
        bad.append("timing qualifiers differ")
    if o["prn"] != r["prn"]:
        bad.append("'as needed' qualifier differs")
    if medication_name and medication_name.lower() not in (rewrite or "").lower():
        bad.append("medication name missing from rewrite")
    return IntegrityResult(not bad, bad)


def introduces_new_facts(original: str, edited: str) -> bool:
    """Reviewer edits may not add numbers/doses/durations that the source never stated."""
    return bool(critical_facts(edited)["numbers"] - critical_facts(original)["numbers"])


def translation_check(original: str, translated: str) -> IntegrityResult:
    """Translations keep every numeric value (doses, counts, days). Unit/negation words are language-specific,
    so only the numbers are compared; Tamil text must therefore use numerals (e.g. '14')."""
    vals = lambda t: {n for n, _ in critical_facts(t)["numbers"]}  # noqa: E731
    o, t = vals(original), vals(translated)
    if o != t:
        return IntegrityResult(False, [f"numbers differ: source {sorted(o)} vs translation {sorted(t)}"])
    return IntegrityResult(True)
