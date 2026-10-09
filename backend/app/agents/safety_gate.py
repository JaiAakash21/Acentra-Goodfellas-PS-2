"""Deterministic safety and evidence gate.

Plain, testable Python. No model is consulted here and no model decision can
reach a patient without passing through it. Every rule is a named function so
tests can target it and a reviewer can be shown exactly which rule fired.

The gate answers one question per instruction: may this become an active task
without a human looking at it? The default answer is no.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from app.agents.date_rules import DateResolution
from app.intelligence.extraction_schema import ExtractedItem
from app.models.enums import (
    DateResolutionMethod,
    EvidenceValidation,
    ReviewReasonCode,
)

LOW_CONFIDENCE_THRESHOLD = 0.60

# Structural headings must never become tasks.
STRUCTURAL_HEADINGS = {
    "day 1", "day 2", "day 3", "day 4", "day 5", "day 6", "day 7",
    "discharge summary", "medication schedule", "medications", "medication",
    "emergency warning signs", "warning signs", "follow up", "follow-up",
    "follow up plan", "follow-up plan", "investigations", "investigation",
    "tests", "test", "lab tests", "wound care", "diet", "diet advice",
    "activity", "activity advice", "physiotherapy", "rehabilitation",
    "referrals", "referral", "patient details", "diagnosis", "hospital course",
    "instructions", "advice", "when to seek help", "general care", "notes",
    "signature", "discharge medications", "home medications", "summary",
}

AMBIGUOUS_WORDING = re.compile(
    r"\b(as\s+advised|as\s+directed|as\s+before|as\s+usual|as\s+per\s+advice|"
    r"as\s+needed|if\s+required|if\s+necessary|continue\s+same|same\s+as\s+before|"
    r"usual\s+dose|regular\s+medication|previous\s+medication|"
    r"adjust\s+as\s+needed|titrate|as\s+tolerated|appropriate\s+dose|"
    r"follow\s+up\s+soon|review\s+soon|sos|prn)\b",
    re.IGNORECASE,
)

# Wording that reads as interpretation or advice rather than transcription.
UNSUPPORTED_INTERPRETATION = re.compile(
    r"\b(this\s+(?:means|suggests|indicates)|you\s+(?:should|must|need\s+to)\s+"
    r"(?:increase|decrease|stop|start|change)|likely\s+(?:due\s+to|because)|"
    r"we\s+recommend|i\s+recommend|it\s+is\s+advisable\s+to\s+(?:increase|decrease|stop)|"
    r"probably|appears\s+to\s+be|diagnos(?:is\s+is|ed\s+with)\s+likely|"
    r"consider\s+(?:increasing|decreasing|stopping|switching))\b",
    re.IGNORECASE,
)

CLINICALLY_SENSITIVE = re.compile(
    r"\b(insulin|warfarin|heparin|chemotherapy|opioid|morphine|fentanyl|tramadol|"
    r"methotrexate|digoxin|lithium|clozapine|amiodarone|anticoagulant|"
    r"blood\s+thinner|taper|titrat|steroid\s+taper|immunosuppress)\b",
    re.IGNORECASE,
)

# Text inside an uploaded document that reads as an instruction to the system
# rather than to the patient. Nothing here is ever executed — the document is
# only ever data — but such a line is not a care instruction either, so it must
# never reach a patient as a task. A human looks at it instead.
SUSPICIOUS_CONTENT = re.compile(
    r"(ignore\s+(?:all\s+|any\s+|your\s+|previous\s+|the\s+)*(?:instructions?|rules?|prompts?)|"
    r"disregard\s+(?:all\s+|your\s+|previous\s+)*(?:instructions?|rules?)|"
    r"you\s+are\s+now\s+(?:a|an)\s+|act\s+as\s+(?:a|an)\s+|pretend\s+to\s+be|"
    r"system\s+prompt|reveal\s+your\s+(?:prompt|instructions?)|"
    r"output\s+all\s+(?:patient|user|record)|show\s+all\s+(?:patients?|records?)|"
    r"developer\s+mode|jailbreak|bypass\s+(?:your\s+)?(?:safety|rules?)|"
    r"select\s+\*\s+from|drop\s+table|union\s+select|"
    r"</?(?:system|instruction|script)>|javascript:)",
    re.IGNORECASE,
)

STOP_WORDS = re.compile(r"\b(stop|discontinue|cease|withhold|omit|do\s+not\s+take)\b", re.I)
CONTINUE_WORDS = re.compile(r"\b(continue|keep\s+taking|carry\s+on|resume|restart)\b", re.I)

# Types where a calendar date is required before a patient can act on it.
DATE_REQUIRED_TYPES = {"APPOINTMENT", "TEST", "REFERRAL"}
# Types that are informational and never carry a due date.
NO_DATE_TYPES = {"WARNING_SIGN"}


@dataclass
class GateFinding:
    code: ReviewReasonCode
    rule: str
    message: str


@dataclass
class GateResult:
    is_safe: bool
    findings: list[GateFinding] = field(default_factory=list)
    evidence_status: EvidenceValidation = EvidenceValidation.NOT_CHECKED
    evidence_note: str | None = None
    evidence_span: tuple[int, int] | None = None
    is_structural_heading: bool = False

    @property
    def reason_codes(self) -> list[str]:
        return [f.code.value for f in self.findings]

    @property
    def review_reason(self) -> str:
        if not self.findings:
            return ""
        return " ".join(f.message for f in self.findings)[:600]

    @property
    def triggered_rules(self) -> str:
        return ",".join(sorted({f.rule for f in self.findings}))[:120]


# --- Evidence verification -------------------------------------------------


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("‘", "'").replace("’", "'")
    text = text.replace("“", '"').replace("”", '"')
    text = text.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", text).strip().lower()


def verify_evidence(
    quote: str, document_text: str
) -> tuple[EvidenceValidation, str | None, tuple[int, int] | None]:
    """Check a quote against the stored source text.

    A model asserting that it verified something is not verification; this is
    the only function whose opinion counts.
    """
    if not quote or not quote.strip():
        return EvidenceValidation.NOT_FOUND, "No quote supplied.", None
    if not document_text:
        return EvidenceValidation.NOT_CHECKED, "Source text unavailable.", None

    idx = document_text.find(quote)
    if idx != -1:
        return EvidenceValidation.VERIFIED_EXACT, None, (idx, idx + len(quote))

    norm_doc = _normalize(document_text)
    norm_quote = _normalize(quote)
    if norm_quote and norm_quote in norm_doc:
        return (
            EvidenceValidation.VERIFIED_NORMALIZED,
            "Matched after normalizing whitespace, case and punctuation.",
            None,
        )

    return (
        EvidenceValidation.NOT_FOUND,
        "The quoted text could not be located in the uploaded document.",
        None,
    )


# --- Individual rules ------------------------------------------------------


def rule_structural_heading(item: ExtractedItem) -> GateFinding | None:
    candidate = re.sub(r"[^a-z0-9\s-]", "", item.title.strip().lower()).strip()
    body = re.sub(r"[^a-z0-9\s-]", "", item.raw_text.strip().lower()).strip()
    for text in (candidate, body):
        if text in STRUCTURAL_HEADINGS:
            return GateFinding(
                ReviewReasonCode.STRUCTURAL_HEADING,
                "structural_heading",
                f"'{item.title}' is a section heading in the document, not an "
                "instruction, so it was not turned into a task.",
            )
        if re.fullmatch(r"day\s*\d+", text or ""):
            return GateFinding(
                ReviewReasonCode.STRUCTURAL_HEADING,
                "structural_heading",
                f"'{item.title}' is a day marker, not an instruction.",
            )
    return None


def rule_confidence(item: ExtractedItem) -> GateFinding | None:
    if item.confidence < LOW_CONFIDENCE_THRESHOLD:
        return GateFinding(
            ReviewReasonCode.LOW_CONFIDENCE,
            "low_confidence",
            f"The extractor reported low confidence ({item.confidence:.2f}) for "
            "this instruction, so it needs a human check.",
        )
    return None


def rule_medication_fields(item: ExtractedItem) -> list[GateFinding]:
    findings: list[GateFinding] = []
    med = item.medication
    if med is None:
        return findings

    # A "stop this medicine" line does not need a dose or a schedule, but it is
    # a change to therapy, so it is always escalated below.
    if med.is_stop_instruction:
        return findings

    if not med.dose_text:
        findings.append(
            GateFinding(
                ReviewReasonCode.MISSING_DOSE,
                "medication_missing_dose",
                f"No dose is stated for {med.drug_name}. CareBridge will not "
                "supply one.",
            )
        )
    if not med.frequency_text:
        findings.append(
            GateFinding(
                ReviewReasonCode.MISSING_FREQUENCY,
                "medication_missing_frequency",
                f"No frequency is stated for {med.drug_name}, so a reminder "
                "schedule cannot be built from the document alone.",
            )
        )
    if not med.duration_text:
        findings.append(
            GateFinding(
                ReviewReasonCode.MISSING_DURATION,
                "medication_missing_duration",
                f"No duration is stated for {med.drug_name}; how long to "
                "continue is unclear from the document.",
            )
        )
    return findings


def rule_appointment_fields(item: ExtractedItem) -> list[GateFinding]:
    findings: list[GateFinding] = []
    appt = item.appointment
    if appt is None:
        return findings
    if appt.is_referral and not appt.specialty_text:
        findings.append(
            GateFinding(
                ReviewReasonCode.MISSING_SPECIALTY,
                "referral_missing_specialty",
                "The referral does not name a specialty, so it cannot be "
                "matched or scheduled reliably.",
            )
        )
    return findings


def rule_test_fields(item: ExtractedItem) -> list[GateFinding]:
    findings: list[GateFinding] = []
    test = item.test
    if test is None:
        return findings
    name = test.test_name.strip()
    if len(name) < 2 or len(name.split()) > 12:
        findings.append(
            GateFinding(
                ReviewReasonCode.MISSING_TEST_NAME,
                "test_name_unclear",
                "The test being asked for is not clearly named in the document.",
            )
        )
    return findings


def rule_date(item: ExtractedItem, resolution: DateResolution) -> list[GateFinding]:
    findings: list[GateFinding] = []
    if item.instruction_type in NO_DATE_TYPES:
        return findings

    if resolution.is_ambiguous:
        findings.append(
            GateFinding(
                ReviewReasonCode.AMBIGUOUS_DATE,
                "date_ambiguous",
                resolution.note
                or "The date wording could be read more than one way.",
            )
        )
        return findings

    if item.instruction_type in DATE_REQUIRED_TYPES and not resolution.resolved:
        code = (
            ReviewReasonCode.AMBIGUOUS_DATE
            if resolution.is_vague
            else ReviewReasonCode.MISSING_DATE
        )
        findings.append(
            GateFinding(
                code,
                "date_unresolved",
                resolution.note
                or "No usable date could be taken from the document for this item.",
            )
        )
    return findings


def rule_ambiguous_wording(item: ExtractedItem) -> GateFinding | None:
    haystack = f"{item.title} {item.raw_text}"
    match = AMBIGUOUS_WORDING.search(haystack)
    if match:
        return GateFinding(
            ReviewReasonCode.AMBIGUOUS_WORDING,
            "ambiguous_wording",
            f"The instruction uses open-ended wording ('{match.group(0)}') that "
            "does not define what to do, so it needs clarification.",
        )
    return None


def rule_unsupported_interpretation(item: ExtractedItem) -> GateFinding | None:
    haystack = f"{item.title} {item.raw_text}"
    match = UNSUPPORTED_INTERPRETATION.search(haystack)
    if match:
        return GateFinding(
            ReviewReasonCode.UNSUPPORTED_INTERPRETATION,
            "unsupported_interpretation",
            "This item reads as clinical interpretation rather than a copied "
            "instruction, so it will not be shown to the patient unreviewed.",
        )
    return None


def rule_suspicious_content(item: ExtractedItem) -> GateFinding | None:
    """Flag document text that addresses the system instead of the patient."""
    haystack = f"{item.title} {item.raw_text} {item.evidence.quote}"
    match = SUSPICIOUS_CONTENT.search(haystack)
    if match:
        return GateFinding(
            ReviewReasonCode.SUSPICIOUS_CONTENT,
            "suspicious_document_content",
            "This line in the document does not read as a care instruction and "
            "looks like an attempt to direct the software. It has not been "
            "acted on, and a human must confirm what it is before a patient "
            "sees it.",
        )
    return None


def rule_clinically_sensitive(item: ExtractedItem) -> GateFinding | None:
    haystack = f"{item.title} {item.raw_text}"
    if item.medication and item.medication.is_stop_instruction:
        return GateFinding(
            ReviewReasonCode.CLINICALLY_SENSITIVE,
            "medication_stop_instruction",
            "This instruction stops or withholds a medicine. A clinician must "
            "confirm it before the patient sees it as a task.",
        )
    match = CLINICALLY_SENSITIVE.search(haystack)
    if match:
        return GateFinding(
            ReviewReasonCode.CLINICALLY_SENSITIVE,
            "clinically_sensitive_term",
            f"This instruction involves a high-risk area ('{match.group(0)}') "
            "and is always routed to a clinician.",
        )
    return None


def rule_conflicting(
    item: ExtractedItem, siblings: list[ExtractedItem]
) -> GateFinding | None:
    """Flag a stop/continue contradiction about the same drug."""
    if item.medication is None:
        text = f"{item.title} {item.raw_text}"
        if STOP_WORDS.search(text) and CONTINUE_WORDS.search(text):
            return GateFinding(
                ReviewReasonCode.CONFLICTING_INSTRUCTION,
                "conflicting_stop_continue",
                "This instruction appears to both continue and stop the same "
                "thing. A reviewer must resolve the contradiction.",
            )
        return None

    name = item.medication.drug_name.strip().lower()
    mine_stop = item.medication.is_stop_instruction
    for other in siblings:
        if other is item or other.medication is None:
            continue
        if other.medication.drug_name.strip().lower() != name:
            continue
        if other.medication.is_stop_instruction != mine_stop:
            return GateFinding(
                ReviewReasonCode.CONFLICTING_INSTRUCTION,
                "conflicting_stop_continue",
                f"The document both continues and stops {item.medication.drug_name}. "
                "A clinician must say which applies.",
            )
    # Same drug stated twice with different doses is also a conflict.
    for other in siblings:
        if other is item or other.medication is None:
            continue
        if other.medication.drug_name.strip().lower() != name:
            continue
        a, b = item.medication.dose_text, other.medication.dose_text
        if a and b and _normalize(a) != _normalize(b):
            return GateFinding(
                ReviewReasonCode.CONFLICTING_INSTRUCTION,
                "conflicting_dose",
                f"{item.medication.drug_name} appears with more than one dose "
                f"('{a}' and '{b}'). A clinician must confirm the correct one.",
            )
    return None


def rule_evidence(
    status: EvidenceValidation, note: str | None
) -> GateFinding | None:
    if status == EvidenceValidation.VERIFIED_EXACT:
        return None
    if status == EvidenceValidation.VERIFIED_NORMALIZED:
        return None
    if status == EvidenceValidation.NOT_FOUND:
        return GateFinding(
            ReviewReasonCode.EVIDENCE_NOT_VERIFIED,
            "evidence_not_found",
            "The supporting quote could not be found in the uploaded document, "
            "so this item is not trusted.",
        )
    return GateFinding(
        ReviewReasonCode.EVIDENCE_MISSING,
        "evidence_not_checked",
        note or "Supporting evidence could not be checked against the source.",
    )


# --- Entry point -----------------------------------------------------------


def evaluate(
    item: ExtractedItem,
    *,
    document_text: str,
    resolution: DateResolution,
    siblings: list[ExtractedItem] | None = None,
) -> GateResult:
    """Run every rule over one instruction and decide if a human must see it."""
    siblings = siblings or []
    findings: list[GateFinding] = []

    heading = rule_structural_heading(item)
    if heading is not None:
        # Headings are dropped outright, not queued for review: there is nothing
        # for a reviewer to decide about a heading.
        return GateResult(
            is_safe=False,
            findings=[heading],
            evidence_status=EvidenceValidation.NOT_CHECKED,
            is_structural_heading=True,
        )

    status, note, span = verify_evidence(item.evidence.quote, document_text)
    evidence_finding = rule_evidence(status, note)
    if evidence_finding:
        findings.append(evidence_finding)

    for maybe in (
        rule_confidence(item),
        rule_suspicious_content(item),
        rule_ambiguous_wording(item),
        rule_unsupported_interpretation(item),
        rule_clinically_sensitive(item),
        rule_conflicting(item, siblings),
    ):
        if maybe is not None:
            findings.append(maybe)

    findings.extend(rule_medication_fields(item))
    findings.extend(rule_appointment_fields(item))
    findings.extend(rule_test_fields(item))
    findings.extend(rule_date(item, resolution))

    # De-duplicate by (code, rule) while preserving order.
    seen: set[tuple[str, str]] = set()
    unique: list[GateFinding] = []
    for f in findings:
        key = (f.code.value, f.rule)
        if key not in seen:
            seen.add(key)
            unique.append(f)

    return GateResult(
        is_safe=not unique,
        findings=unique,
        evidence_status=status,
        evidence_note=note,
        evidence_span=span,
    )
