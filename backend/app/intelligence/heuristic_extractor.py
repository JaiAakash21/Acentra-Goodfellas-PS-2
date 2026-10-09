"""Deterministic, offline extractor for local development and tests.

This is **not** a substitute for the Gemini extraction agent and is never
selected silently — `Settings.effective_extraction_engine` only returns
"heuristic" when an operator set `EXTRACTION_ENGINE=heuristic` or explicitly
allowed the fallback, and production configuration refuses it outright.

Design notes:

* It only ever copies spans out of the document, so every evidence quote is a
  genuine character-for-character match and the evidence verifier can confirm
  it the same way it confirms Gemini output.
* `confidence` reports how completely the regexes parsed a line, not a belief
  about clinical correctness. A fully-parsed `Tab. X 25 mg twice daily for 30
  days` scores high because the parse is unambiguous; a line like "continue as
  advised" scores low and will be sent to human review by the safety gate.
* It never fills in a missing dose, frequency, duration or date.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.intelligence.extraction_schema import (
    AppointmentDetail,
    CareDetail,
    DocumentFacts,
    ExtractedItem,
    ExtractionResult,
    MedicationDetail,
    SourceEvidence,
    TestDetail,
    WarningSignDetail,
)

MAX_CONFIDENCE = 0.85

# Headings are structure, never tasks.
HEADING_PATTERNS = [
    r"^day\s*\d+$",
    r"^discharge\s+summary$",
    r"^medications?(\s+schedule|\s+on\s+discharge|\s+at\s+discharge)?$",
    r"^medication\s+schedule$",
    r"^emergency\s+warning\s+signs?$",
    r"^warning\s+signs?$",
    r"^follow[-\s]?ups?(\s+plan|\s+appointments?)?$",
    r"^investigations?$",
    r"^tests?(\s+required)?$",
    r"^lab(oratory)?\s+tests?$",
    r"^wound\s+care$",
    r"^diet(\s+advice|ary\s+advice)?$",
    r"^activity(\s+advice)?$",
    r"^physiotherapy$",
    r"^rehabilitation$",
    r"^referrals?$",
    r"^patient\s+details?$",
    r"^diagnosis$",
    r"^hospital\s+course$",
    r"^instructions?(\s+at\s+discharge)?$",
    r"^advice(\s+on\s+discharge)?$",
    r"^when\s+to\s+seek\s+help$",
    r"^general\s+care$",
    r"^signature$",
    r"^notes?$",
]
_HEADING_RE = [re.compile(p, re.IGNORECASE) for p in HEADING_PATTERNS]

SECTION_KEYWORDS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"medicat|drugs?|pharmac|prescription", re.I), "MEDICATION"),
    (re.compile(r"follow[-\s]?up|review|opd|appointment", re.I), "APPOINTMENT"),
    (re.compile(r"investigat|lab|test|blood work", re.I), "TEST"),
    (re.compile(r"warning|emergency|seek\s+help|red\s+flag|danger", re.I), "WARNING_SIGN"),
    (re.compile(r"wound|dressing|suture|incision|stitches", re.I), "WOUND_CARE"),
    (re.compile(r"physio|rehab|exercise", re.I), "REHABILITATION"),
    (re.compile(r"diet|nutrition|food|fluid", re.I), "DIET"),
    (re.compile(r"activity|lifting|driving|rest|walk", re.I), "ACTIVITY"),
    (re.compile(r"referral", re.I), "REFERRAL"),
]

DOSE_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(mg|mcg|g|ml|iu|units?|tabs?|tablets?|caps?|puffs?|drops?)\b",
    re.IGNORECASE,
)
ROUTE_RE = re.compile(
    r"\b(PO|P\.O\.|oral(?:ly)?|IV|I\.V\.|IM|I\.M\.|SC|S\.C\.|subcutaneous|"
    r"sublingual|topical(?:ly)?|inhaled|nebulis|per\s+rectum)\b",
    re.IGNORECASE,
)
FREQUENCY_RE = re.compile(
    r"\b(once\s+(?:a\s+|per\s+)?daily|once\s+(?:a\s+)?day|twice\s+(?:a\s+|per\s+)?daily|"
    r"twice\s+(?:a\s+)?day|thrice\s+(?:a\s+|per\s+)?daily|three\s+times\s+(?:a\s+|per\s+)?day|"
    r"four\s+times\s+(?:a\s+|per\s+)?day|every\s+\d+\s+hours?|every\s+other\s+day|"
    r"alternate\s+days?|weekly|once\s+a\s+week|at\s+bedtime|OD|BD|BID|TDS|TID|QID|HS|QHS|"
    r"SOS|PRN)\b",
    re.IGNORECASE,
)
DURATION_RE = re.compile(
    r"\bfor\s+(\d+)\s*(day|days|week|weeks|month|months)\b", re.IGNORECASE
)
LIFELONG_RE = re.compile(r"\b(lifelong|life\s*long|continue\s+indefinitely|ongoing)\b", re.I)
TIMING_RE = re.compile(
    r"\b(after\s+(?:food|meals?|breakfast|lunch|dinner)|before\s+(?:food|meals?|breakfast|"
    r"lunch|dinner)|with\s+(?:food|meals?)|empty\s+stomach|morning|night|bedtime|"
    r"\d{1,2}(?::\d{2})?\s*(?:am|pm))\b",
    re.IGNORECASE,
)
DRUG_PREFIX_RE = re.compile(
    r"\b(tab\.?|tablet|cap\.?|capsule|inj\.?|injection|syr\.?|syrup|"
    r"oint\.?|ointment|cream|drops?|inhaler|susp\.?)\s+",
    re.IGNORECASE,
)
STOP_RE = re.compile(r"\b(stop|discontinue|cease|withhold|do\s+not\s+take|omit)\b", re.I)
CONTINUE_RE = re.compile(r"\b(continue|carry\s+on\s+with|keep\s+taking)\b", re.I)

DATE_PATTERNS = [
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)"
        r"[a-z]*\.?\s*,?\s*\d{0,4}\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}"
        r"(?:st|nd|rd|th)?\s*,?\s*\d{0,4}\b",
        re.IGNORECASE,
    ),
]
RELATIVE_DATE_RE = re.compile(
    r"\b(?:in|after|within)\s+(\d+|one|two|three|four|five|six|seven|eight|ten|twelve)\s+"
    r"(day|days|week|weeks|month|months)\b",
    re.IGNORECASE,
)
VAGUE_TIME_RE = re.compile(
    r"\b(soon|shortly|in\s+due\s+course|as\s+advised|as\s+directed|as\s+needed|"
    r"when\s+convenient|periodically|regularly|asap|later)\b",
    re.IGNORECASE,
)

TEST_NAME_HINTS = re.compile(
    r"\b(CBC|complete\s+blood\s+count|lipid\s+profile|fasting\s+blood\s+(?:glucose|sugar)|"
    r"FBS|HbA1c|ECG|EKG|echo(?:cardiogram)?|x[-\s]?ray|ultrasound|USG|CT\s+scan|MRI|"
    r"creatinine|urea|LFT|liver\s+function|RFT|renal\s+function|KFT|TSH|INR|PT[/-]INR|"
    r"urine\s+routine|troponin|serum\s+electrolytes|blood\s+pressure)\b",
    re.IGNORECASE,
)

BULLET_RE = re.compile(r"^\s*(?:[-*•●▪>]|\d+[.)])\s+")
LABEL_RE = re.compile(r"^([A-Za-z][A-Za-z /&'()-]{2,40})\s*:\s*(.*)$")

# Sections that describe the admission rather than instruct the patient. Their
# contents are narrative and header facts, never follow-up tasks.
NARRATIVE_SECTIONS = re.compile(
    r"patient\s+details?|^diagnos|hospital\s+course|clinical\s+summary|"
    r"history|examination|procedure\s+performed|condition\s+at\s+discharge|"
    r"signature|prepared\s+by|summary$",
    re.IGNORECASE,
)

# Header labels whose values are metadata, not instructions.
HEADER_LABEL_RE = re.compile(
    r"^(patient|name|age|sex|gender|mrn|uhid|id|ip\s*no|op\s*no|admission|discharge|"
    r"date\s+of|doa|dod|consultant|attending|treating|department|unit|hospital|ward|"
    r"bed|dob|phone|mobile|address|primary\s+diagnos|diagnos|final\s+diagnos|"
    r"signature|prepared|reviewed|speciality|specialty|blood\s+group|"
    r"synthetic\s+mrn|referred\s+by)",
    re.IGNORECASE,
)

# Lines that are document chrome rather than clinical content.
CHROME_RE = re.compile(
    r"^(synthetic\s+discharge\s+summary|discharge\s+summary|"
    r".*for\s+demonstration\s+only.*|.*synthetic\s+(?:facility|record|hospital).*|"
    r".*this\s+is\s+a\s+synthetic.*|page\s+\d+(\s+of\s+\d+)?)$",
    re.IGNORECASE,
)

# Care types where a stated frequency genuinely matters for scheduling.
SCHEDULE_SENSITIVE_CARE = {"WOUND_CARE", "REHABILITATION"}


@dataclass
class _Line:
    text: str
    start: int
    end: int
    section: str | None


def _is_heading(line: str) -> bool:
    stripped = line.strip().rstrip(":").strip()
    if not stripped:
        return False
    for pattern in _HEADING_RE:
        if pattern.match(stripped):
            return True
    # ALL-CAPS short lines with no sentence content read as headings.
    letters = [c for c in stripped if c.isalpha()]
    if (
        len(stripped) <= 60
        and letters
        and all(c.isupper() for c in letters)
        and not DOSE_RE.search(stripped)
        and len(stripped.split()) <= 6
    ):
        return True
    return False


def _section_for(heading: str) -> str:
    for pattern, kind in SECTION_KEYWORDS:
        if pattern.search(heading):
            return kind
    return "GENERAL_CARE"


def _split_lines(text: str) -> list[_Line]:
    out: list[_Line] = []
    offset = 0
    current_section: str | None = None
    for raw in text.splitlines(keepends=True):
        stripped = raw.strip()
        start = offset + (len(raw) - len(raw.lstrip()))
        end = start + len(stripped)
        offset += len(raw)
        if not stripped:
            continue
        if _is_heading(stripped):
            current_section = stripped.rstrip(":").strip()
            continue
        out.append(_Line(text=stripped, start=start, end=end, section=current_section))
    return out


def _find_date_text(text: str) -> str | None:
    for pattern in DATE_PATTERNS:
        m = pattern.search(text)
        if m:
            return m.group(0).strip()
    m = RELATIVE_DATE_RE.search(text)
    if m:
        return m.group(0).strip()
    m = VAGUE_TIME_RE.search(text)
    if m:
        return m.group(0).strip()
    return None


def _strip_bullet(text: str) -> str:
    return BULLET_RE.sub("", text).strip()


def _guess_drug_name(body: str) -> str | None:
    """Pull a drug name from a medication line without inventing one."""
    working = body
    m = DRUG_PREFIX_RE.search(working)
    if m:
        working = working[m.end() :]
    else:
        working = CONTINUE_RE.sub("", working, count=1)
        working = STOP_RE.sub("", working, count=1)
    working = working.strip(" .,:;-")
    dose = DOSE_RE.search(working)
    if dose:
        working = working[: dose.start()]
    else:
        for pattern in (FREQUENCY_RE, ROUTE_RE, DURATION_RE):
            hit = pattern.search(working)
            if hit:
                working = working[: hit.start()]
                break
    # Trailing qualifiers ("... at the previous dose", "... as before") are not
    # part of the drug name. Keeping them would make the same drug look like two
    # different ones and hide stop/continue conflicts from the safety gate.
    working = re.split(
        r"\s+(?:at|as|per|in|to\s+be|with|when|if|for)\s+", working, maxsplit=1
    )[0]

    name = working.strip(" .,:;-()")
    name = re.sub(r"\s{2,}", " ", name)
    if not name or len(name) < 3 or len(name.split()) > 5:
        return None
    if name.lower() in {"medication", "medicine", "medicines", "drugs", "the medication"}:
        return None
    return name


def _looks_like_medication(body: str, section: str | None) -> bool:
    if DRUG_PREFIX_RE.search(body):
        return True
    if section and _section_for(section) == "MEDICATION":
        return True
    if DOSE_RE.search(body) and (FREQUENCY_RE.search(body) or ROUTE_RE.search(body)):
        return True
    return False


def _classify(body: str, section: str | None) -> str:
    section_kind = _section_for(section) if section else None

    if _looks_like_medication(body, section):
        return "MEDICATION"
    if section_kind == "WARNING_SIGN":
        return "WARNING_SIGN"
    if re.search(r"\b(if you|seek|call|go to|emergency|immediately|rush to)\b", body, re.I) and (
        re.search(r"\b(chest pain|bleeding|breathless|fever|swelling|giddiness|fainting|"
                  r"palpitation|vomiting|pain|discharge|redness|numbness)\b", body, re.I)
    ):
        return "WARNING_SIGN"
    if TEST_NAME_HINTS.search(body) and not re.search(r"\bOPD\b|\breview\b", body, re.I):
        return "TEST"
    if section_kind == "TEST":
        return "TEST"
    if re.search(r"\brefer(ral|red)?\b", body, re.I):
        return "REFERRAL"
    if section_kind == "APPOINTMENT" or re.search(
        r"\b(follow[-\s]?up|review|OPD|consult|visit|appointment|see\s+(?:the\s+)?dr)\b", body, re.I
    ):
        return "APPOINTMENT"
    if section_kind in {"WOUND_CARE", "REHABILITATION", "DIET", "ACTIVITY", "REFERRAL"}:
        return section_kind
    if re.search(r"\b(wound|dressing|suture|stitches|incision)\b", body, re.I):
        return "WOUND_CARE"
    if re.search(r"\b(physio|exercise|rehab|mobilis|mobiliz|walking\s+programme)\b", body, re.I):
        return "REHABILITATION"
    if re.search(r"\b(diet|salt|fluid|water intake|food|eat|drink)\b", body, re.I):
        return "DIET"
    if re.search(r"\b(lift|driving|activity|rest|climb|strenuous)\b", body, re.I):
        return "ACTIVITY"
    return "GENERAL_CARE"


def _build_medication(body: str, confidence_fields: list[bool]) -> MedicationDetail | None:
    drug = _guess_drug_name(body)
    if not drug:
        return None
    dose = DOSE_RE.search(body)
    route = ROUTE_RE.search(body)
    freq = FREQUENCY_RE.search(body)
    duration = DURATION_RE.search(body) or LIFELONG_RE.search(body)
    timing = TIMING_RE.search(body)

    confidence_fields.extend([bool(dose), bool(freq), bool(duration)])
    return MedicationDetail(
        drug_name=drug,
        dose_text=dose.group(0).strip() if dose else None,
        route=route.group(0).strip() if route else None,
        frequency_text=freq.group(0).strip() if freq else None,
        timing_text=timing.group(0).strip() if timing else None,
        duration_text=duration.group(0).strip() if duration else None,
        is_stop_instruction=bool(STOP_RE.search(body)),
        special_note=None,
    )


def _title_from(body: str, limit: int = 110) -> str:
    cleaned = " ".join(body.split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit].rsplit(" ", 1)[0]
    return f"{cut}…"


def _document_facts(text: str) -> DocumentFacts:
    facts: dict[str, str | None] = {
        "primary_diagnosis_text": None,
        "admission_date_text": None,
        "discharge_date_text": None,
        "attending_clinician_text": None,
        "department": None,
    }
    label_map = [
        (re.compile(r"^(primary\s+)?diagnos[ei]s$", re.I), "primary_diagnosis_text"),
        (re.compile(r"^admission\s+date$|^date\s+of\s+admission$", re.I), "admission_date_text"),
        (re.compile(r"^discharge\s+date$|^date\s+of\s+discharge$", re.I), "discharge_date_text"),
        (
            re.compile(r"^(attending|treating)\s+(consultant|physician|doctor|clinician)$", re.I),
            "attending_clinician_text",
        ),
        (re.compile(r"^(department|unit|speciality|specialty)$", re.I), "department"),
    ]
    for raw in text.splitlines():
        m = LABEL_RE.match(raw.strip())
        if not m:
            continue
        label, value = m.group(1).strip(), m.group(2).strip()
        if not value:
            continue
        for pattern, key in label_map:
            if pattern.match(label) and facts[key] is None:
                facts[key] = value
                break
    return DocumentFacts(**facts)


def extract(document_text: str) -> ExtractionResult:
    """Deterministically lift instructions out of a discharge summary."""
    items: list[ExtractedItem] = []
    seen_quotes: set[str] = set()

    for line in _split_lines(document_text):
        body_full = _strip_bullet(line.text)
        if len(body_full) < 6:
            continue

        # Narrative and header sections describe the stay; they do not instruct.
        if line.section and NARRATIVE_SECTIONS.search(line.section):
            continue
        # Content before the first heading is title/letterhead material.
        if line.section is None:
            continue
        if CHROME_RE.match(body_full.strip()):
            continue

        # "Label: value" lines are header facts, not instructions, unless the
        # value itself reads like one.
        label_match = LABEL_RE.match(body_full)
        body = body_full
        if label_match:
            label, value = label_match.group(1).strip(), label_match.group(2).strip()
            if not value or len(value) < 6:
                continue
            if HEADER_LABEL_RE.match(label):
                continue
            body = value

        if _is_heading(body):
            continue

        quote = line.text
        if quote in seen_quotes:
            continue
        seen_quotes.add(quote)

        kind = _classify(body, line.section)
        date_text = _find_date_text(body)
        completeness: list[bool] = []

        medication = appointment = test = warning = care = None

        if kind == "MEDICATION":
            medication = _build_medication(body, completeness)
            if medication is None:
                kind = "GENERAL_CARE"

        if kind in {"APPOINTMENT", "REFERRAL"}:
            spec = re.search(
                r"\b(cardiolog|orthopaed|orthoped|neurolog|nephrolog|physiotherap|"
                r"dermatolog|general\s+medicine|general\s+surgery|endocrinolog|"
                r"pulmonolog|gastroenterolog|urolog|psychiatr|ophthalmolog|ENT|dental)\w*",
                body,
                re.I,
            )
            appointment = AppointmentDetail(
                purpose=_title_from(body, 200),
                specialty_text=spec.group(0).strip() if spec else None,
                clinician_text=None,
                location_text=(
                    "OPD" if re.search(r"\bOPD\b", body, re.I) else None
                ),
                date_text=date_text,
                time_text=None,
                is_referral=(kind == "REFERRAL"),
            )
            completeness.extend([bool(date_text), bool(spec)])

        elif kind == "TEST":
            hint = TEST_NAME_HINTS.search(body)
            test = TestDetail(
                test_name=hint.group(0).strip() if hint else _title_from(body, 150),
                preparation_text=(
                    "fasting" if re.search(r"\bfasting\b", body, re.I) else None
                ),
                date_text=date_text,
                location_text=None,
            )
            completeness.extend([bool(hint), bool(date_text)])

        elif kind == "WARNING_SIGN":
            action = re.search(
                r"((?:immediately\s+)?(?:contact|call|report|visit|go\s+to|rush\s+to|seek)[^.;]{0,120})",
                body,
                re.I,
            )
            warning = WarningSignDetail(
                sign_text=_title_from(body, 400),
                action_text=action.group(1).strip() if action else None,
            )
            completeness.append(bool(action))

        elif kind != "MEDICATION":
            freq = FREQUENCY_RE.search(body) or re.search(
                r"\b(daily|twice\s+a\s+day|every\s+day|each\s+morning|every\s+\d+\s+hours?|"
                r"\d+\s+times\s+(?:a\s+)?day)\b",
                body,
                re.I,
            )
            dur = DURATION_RE.search(body) or LIFELONG_RE.search(body)
            care = CareDetail(
                instruction_text=_title_from(body, 400),
                frequency_text=freq.group(0).strip() if freq else None,
                duration_text=dur.group(0).strip() if dur else None,
                date_text=date_text,
            )
            # Diet and activity advice does not need a schedule to be actionable,
            # so a missing frequency should not drag its confidence down. Wound
            # care and rehab genuinely do need one.
            if kind in SCHEDULE_SENSITIVE_CARE:
                completeness.append(bool(freq))

        # Confidence = how completely the regexes parsed the line, capped to
        # reflect that this is a heuristic, not a language model.
        if completeness:
            ratio = sum(1 for c in completeness if c) / len(completeness)
        else:
            ratio = 0.5
        confidence = round(min(MAX_CONFIDENCE, 0.40 + 0.45 * ratio), 2)

        if VAGUE_TIME_RE.search(body):
            confidence = min(confidence, 0.45)
        if len(body.split()) <= 3:
            confidence = min(confidence, 0.45)

        try:
            items.append(
                ExtractedItem(
                    instruction_type=kind,  # type: ignore[arg-type]
                    title=_title_from(body),
                    raw_text=body_full,
                    confidence=confidence,
                    date_text=date_text,
                    evidence=SourceEvidence(
                        quote=quote,
                        section_label=line.section,
                        page_number=None,
                    ),
                    medication=medication,
                    appointment=appointment,
                    test=test,
                    warning_sign=warning,
                    care=care,
                )
            )
        except Exception:
            # A line we cannot represent safely is dropped rather than guessed at.
            continue

    return ExtractionResult(document_facts=_document_facts(document_text), items=items)
