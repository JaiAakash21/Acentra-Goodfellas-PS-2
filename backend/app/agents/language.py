"""Patient-friendly language agent (English, Tamil, Hindi).

Two strategies, both of which preserve drug names, numbers, units, dates and
the meaning of warning signs:

* **Template composition** (always available). Patient-facing sentences are
  composed from the *structured* fields the extractor already captured, so the
  drug name, dose and frequency are copied, never re-worded. Frequency and
  timing phrases are mapped through a fixed glossary.
* **Model simplification** (only when Gemini is configured) for free-text care
  instructions that have no structured form.

When neither can produce a faithful translation, the original wording is
returned unchanged and marked as untranslated. A missing translation is a
visible gap, not an invented sentence. The original English is always stored
alongside every rewrite so the UI can show them side by side.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.enums import InstructionType, Language

logger = get_logger("carebridge.language")

SUPPORTED_LANGUAGES = [Language.EN.value, Language.TA.value, Language.HI.value]

# Romanized greetings the assistant and UI should recognise.
ROMANIZED_GREETINGS = {
    "vanakkam": Language.TA.value,
    "vanakam": Language.TA.value,
    "namaste": Language.HI.value,
    "namaskar": Language.HI.value,
    "namaskaram": Language.HI.value,
    "hello": Language.EN.value,
    "hi": Language.EN.value,
    "hey": Language.EN.value,
    "good morning": Language.EN.value,
}

# --- Fixed glossaries. Each entry is a faithful rendering, not a paraphrase. --

FREQUENCY_GLOSSARY: dict[str, dict[str, str]] = {
    "once daily": {"en": "once a day", "ta": "தினமும் ஒரு முறை", "hi": "दिन में एक बार"},
    "once a day": {"en": "once a day", "ta": "தினமும் ஒரு முறை", "hi": "दिन में एक बार"},
    "od": {"en": "once a day", "ta": "தினமும் ஒரு முறை", "hi": "दिन में एक बार"},
    "twice daily": {"en": "twice a day", "ta": "தினமும் இரு முறை", "hi": "दिन में दो बार"},
    "twice a day": {"en": "twice a day", "ta": "தினமும் இரு முறை", "hi": "दिन में दो बार"},
    "bd": {"en": "twice a day", "ta": "தினமும் இரு முறை", "hi": "दिन में दो बार"},
    "bid": {"en": "twice a day", "ta": "தினமும் இரு முறை", "hi": "दिन में दो बार"},
    "thrice daily": {"en": "three times a day", "ta": "தினமும் மூன்று முறை", "hi": "दिन में तीन बार"},
    "three times a day": {"en": "three times a day", "ta": "தினமும் மூன்று முறை", "hi": "दिन में तीन बार"},
    "tds": {"en": "three times a day", "ta": "தினமும் மூன்று முறை", "hi": "दिन में तीन बार"},
    "tid": {"en": "three times a day", "ta": "தினமும் மூன்று முறை", "hi": "दिन में तीन बार"},
    "four times a day": {"en": "four times a day", "ta": "தினமும் நான்கு முறை", "hi": "दिन में चार बार"},
    "qid": {"en": "four times a day", "ta": "தினமும் நான்கு முறை", "hi": "दिन में चार बार"},
    "at bedtime": {"en": "at bedtime", "ta": "படுக்கைக்கு முன்", "hi": "सोते समय"},
    "hs": {"en": "at bedtime", "ta": "படுக்கைக்கு முன்", "hi": "सोते समय"},
    "weekly": {"en": "once a week", "ta": "வாரம் ஒரு முறை", "hi": "सप्ताह में एक बार"},
    "every other day": {"en": "every other day", "ta": "ஒரு நாள் விட்டு ஒரு நாள்", "hi": "एक दिन छोड़कर"},
}

TIMING_GLOSSARY: dict[str, dict[str, str]] = {
    "after food": {"en": "after food", "ta": "உணவுக்குப் பிறகு", "hi": "खाने के बाद"},
    "after meals": {"en": "after food", "ta": "உணவுக்குப் பிறகு", "hi": "खाने के बाद"},
    "before food": {"en": "before food", "ta": "உணவுக்கு முன்", "hi": "खाने से पहले"},
    "before meals": {"en": "before food", "ta": "உணவுக்கு முன்", "hi": "खाने से पहले"},
    "with food": {"en": "with food", "ta": "உணவுடன்", "hi": "खाने के साथ"},
    "empty stomach": {"en": "on an empty stomach", "ta": "வெறும் வயிற்றில்", "hi": "खाली पेट"},
    "morning": {"en": "in the morning", "ta": "காலையில்", "hi": "सुबह"},
    "night": {"en": "at night", "ta": "இரவில்", "hi": "रात में"},
    "bedtime": {"en": "at bedtime", "ta": "படுக்கைக்கு முன்", "hi": "सोते समय"},
}

# Duration units. The number itself is always copied, never re-worded.
# Tamil forms are already in the dative ("for N days"), because the suffix
# cannot simply be appended to the plural stem.
DURATION_UNIT_GLOSSARY: dict[str, dict[str, str]] = {
    "day": {"en": "day", "ta": "நாளுக்கு", "hi": "दिन"},
    "days": {"en": "days", "ta": "நாட்களுக்கு", "hi": "दिन"},
    "week": {"en": "week", "ta": "வாரத்திற்கு", "hi": "सप्ताह"},
    "weeks": {"en": "weeks", "ta": "வாரங்களுக்கு", "hi": "सप्ताह"},
    "month": {"en": "month", "ta": "மாதத்திற்கு", "hi": "महीना"},
    "months": {"en": "months", "ta": "மாதங்களுக்கு", "hi": "महीने"},
}

DURATION_FRAME = {
    "en": " for {n} {unit}",
    "ta": " {n} {unit}",
    "hi": " {n} {unit} तक",
}

LIFELONG_GLOSSARY = {
    "en": " on an ongoing basis",
    "ta": " தொடர்ந்து",
    "hi": " लगातार",
}

_DURATION_PARSE_RE = re.compile(
    r"(?:for\s+)?(\d{1,3})\s*(day|days|week|weeks|month|months)\b", re.IGNORECASE
)
_LIFELONG_PARSE_RE = re.compile(r"lifelong|life\s*long|indefinitely|ongoing", re.IGNORECASE)


def _duration_phrase(duration_text: str | None, lang: str) -> tuple[str, bool]:
    """Render a duration faithfully. Returns (phrase, was_fully_translated)."""
    if not duration_text:
        return "", True
    if _LIFELONG_PARSE_RE.search(duration_text):
        return LIFELONG_GLOSSARY[lang], True
    m = _DURATION_PARSE_RE.search(duration_text)
    if not m:
        # Unrecognised wording is kept verbatim rather than guessed at.
        return f" ({duration_text})", lang == "en"
    number, unit = m.group(1), m.group(2).lower()
    unit_word = DURATION_UNIT_GLOSSARY[unit][lang]
    return DURATION_FRAME[lang].format(n=number, unit=unit_word), True


ROUTE_GLOSSARY: dict[str, dict[str, str]] = {
    "po": {"en": "by mouth", "ta": "வாய் வழியாக", "hi": "मुँह से"},
    "p.o.": {"en": "by mouth", "ta": "வாய் வழியாக", "hi": "मुँह से"},
    "oral": {"en": "by mouth", "ta": "வாய் வழியாக", "hi": "मुँह से"},
    "orally": {"en": "by mouth", "ta": "வாய் வழியாக", "hi": "मुँह से"},
    "sublingual": {"en": "under the tongue", "ta": "நாக்கின் அடியில்", "hi": "जीभ के नीचे"},
    "topical": {"en": "on the skin", "ta": "தோலில்", "hi": "त्वचा पर"},
    "topically": {"en": "on the skin", "ta": "தோலில்", "hi": "त्वचा पर"},
    "inhaled": {"en": "by inhaler", "ta": "இன்ஹேலர் மூலம்", "hi": "इन्हेलर से"},
}

# Sentence frames. {drug}, {dose} and other copied values are never translated.
MEDICATION_FRAME = {
    "en": "Take {drug}{dose}{route}{frequency}{timing}{duration}.",
    "ta": "{drug}{dose}{route}{frequency}{timing}{duration} எடுத்துக் கொள்ளுங்கள்.",
    "hi": "{drug}{dose}{route}{frequency}{timing}{duration} लें।",
}

MEDICATION_STOP_FRAME = {
    "en": "The summary says to stop {drug}. Please confirm this with your care team before changing anything.",
    "ta": "{drug} நிறுத்த வேண்டும் என்று சுருக்கத்தில் உள்ளது. மாற்றம் செய்வதற்கு முன் உங்கள் மருத்துவக் குழுவிடம் உறுதிப்படுத்தவும்.",
    "hi": "सारांश में {drug} बंद करने के लिए कहा गया है। कोई भी बदलाव करने से पहले अपनी देखभाल टीम से पुष्टि करें।",
}

APPOINTMENT_FRAME = {
    "en": "Attend your {what} appointment{where}{when}.",
    "ta": "உங்கள் {what} சந்திப்பிற்கு{where}{when} செல்லுங்கள்.",
    "hi": "अपनी {what} मुलाकात{where}{when} पर जाएँ।",
}

TEST_FRAME = {
    "en": "Get the {what} test done{when}.{prep}",
    "ta": "{what} பரிசோதனையை{when} செய்து கொள்ளுங்கள்.{prep}",
    "hi": "{what} जाँच{when} करवाएँ।{prep}",
}

PREP_FASTING = {
    "en": " You need to fast before this test.",
    "ta": " இந்தப் பரிசோதனைக்கு முன் உணவு உண்ணக் கூடாது.",
    "hi": " इस जाँच से पहले खाली पेट रहना है।",
}

WARNING_FRAME = {
    "en": "Warning sign: {sign}{action}",
    "ta": "எச்சரிக்கை அறிகுறி: {sign}{action}",
    "hi": "चेतावनी संकेत: {sign}{action}",
}

LABELS = {
    "untranslated_note": {
        "en": "",
        "ta": "(இந்த வழிமுறை ஆங்கிலத்தில் உள்ளபடி காட்டப்படுகிறது.)",
        "hi": "(यह निर्देश अंग्रेज़ी में जैसा है वैसा दिखाया गया है।)",
    }
}


@dataclass
class SimplificationResult:
    texts: dict[str, str]
    engine: str
    untranslated_languages: list[str]


def _glossary_lookup(
    value: str | None, glossary: dict[str, dict[str, str]], lang: str
) -> str | None:
    if not value:
        return None
    key = re.sub(r"[.\s]+", " ", value.strip().lower()).strip()
    entry = glossary.get(key)
    if entry:
        return entry[lang]
    # "every 8 hours" style phrases stay as written; they carry numbers.
    return None


def _prefix(value: str | None, sep: str = " ") -> str:
    return f"{sep}{value}" if value else ""


def _medication_sentence(detail: dict, lang: str) -> tuple[str, bool]:
    drug = detail.get("drug_name") or ""
    if detail.get("is_stop_instruction"):
        return MEDICATION_STOP_FRAME[lang].format(drug=drug), False

    dose = detail.get("dose_text")
    route_raw = detail.get("route")
    freq_raw = detail.get("frequency_text")
    timing_raw = detail.get("timing_text")
    duration = detail.get("duration_text")

    route = _glossary_lookup(route_raw, ROUTE_GLOSSARY, lang)
    freq = _glossary_lookup(freq_raw, FREQUENCY_GLOSSARY, lang)
    timing = _glossary_lookup(timing_raw, TIMING_GLOSSARY, lang)

    # If a phrase is not in the glossary we keep the source wording rather than
    # guessing a translation; numbers and units are always kept verbatim.
    faithful = True
    if freq is None and freq_raw:
        freq = freq_raw
        faithful = lang == "en"
    if timing is None and timing_raw:
        timing = timing_raw
        faithful = faithful and lang == "en"
    if route is None and route_raw:
        route = route_raw
        faithful = faithful and lang == "en"

    duration_text, duration_ok = _duration_phrase(duration, lang)
    faithful = faithful and duration_ok

    sentence = MEDICATION_FRAME[lang].format(
        drug=drug,
        dose=_prefix(dose),
        route=_prefix(route),
        frequency=_prefix(freq),
        timing=_prefix(timing),
        duration=duration_text,
    )
    sentence = re.sub(r"\s{2,}", " ", sentence).strip()
    return sentence, faithful


def _appointment_sentence(detail: dict, lang: str, when_text: str | None) -> tuple[str, bool]:
    specialty = detail.get("specialty_text")
    purpose = detail.get("purpose") or ""
    what = specialty or (purpose if lang == "en" else purpose)
    where = detail.get("location_text")
    faithful = bool(specialty) or lang == "en"

    when = ""
    if when_text:
        when = {
            "en": f" on {when_text}",
            "ta": f" ({when_text})",
            "hi": f" ({when_text})",
        }[lang]

    where_part = ""
    if where:
        where_part = {
            "en": f" at {where}",
            "ta": f" ({where})",
            "hi": f" ({where})",
        }[lang]

    sentence = APPOINTMENT_FRAME[lang].format(what=what, where=where_part, when=when)
    return re.sub(r"\s{2,}", " ", sentence).strip(), faithful


def _test_sentence(detail: dict, lang: str, when_text: str | None) -> tuple[str, bool]:
    name = detail.get("test_name") or ""
    when = ""
    if when_text:
        when = {"en": f" on {when_text}", "ta": f" ({when_text})", "hi": f" ({when_text})"}[lang]
    prep = ""
    if (detail.get("preparation_text") or "").lower().startswith("fast"):
        prep = PREP_FASTING[lang]
    sentence = TEST_FRAME[lang].format(what=name, when=when, prep=prep)
    return re.sub(r"\s{2,}", " ", sentence).strip(), True


def _warning_sentence(detail: dict, lang: str) -> tuple[str, bool]:
    sign = detail.get("sign_text") or ""
    action = detail.get("action_text")
    action_part = f" {action}" if action else ""
    sentence = WARNING_FRAME[lang].format(sign=sign, action=action_part)
    # Warning wording is never paraphrased, so non-English output keeps the
    # original clinical sentence verbatim and is marked untranslated.
    return re.sub(r"\s{2,}", " ", sentence).strip(), lang == "en"


def _model_simplify(text: str, languages: list[str]) -> dict[str, str] | None:
    """Optional LLM simplification for free-text care instructions."""
    settings = get_settings()
    if not settings.gemini_configured:
        return None
    try:
        from app.intelligence.gemini_client import (
            GeminiMalformedResponse,
            call_gemini,
            extract_json_object,
            load_prompt,
        )

        prompt = load_prompt("simplify_v1.md").replace("{{INSTRUCTION_TEXT}}", text[:1500])
        prompt = prompt.replace("{{LANGUAGES}}", ", ".join(languages))
        result = call_gemini(prompt, temperature=0.1)
        payload = extract_json_object(result.text)
        out: dict[str, str] = {}
        for lang in languages:
            value = payload.get(lang)
            if isinstance(value, str) and value.strip():
                out[lang] = value.strip()[:1000]
        return out or None
    except (GeminiMalformedResponse, Exception):  # noqa: B014 - any failure is non-fatal
        logger.warning("model simplification unavailable; keeping original wording")
        return None


def simplify_instruction(
    *,
    instruction_type: InstructionType | str,
    original_text: str,
    payload: dict,
    resolved_date_text: str | None = None,
    languages: list[str] | None = None,
) -> SimplificationResult:
    """Produce patient-friendly text per language, preserving clinical values."""
    langs = languages or SUPPORTED_LANGUAGES
    kind = (
        instruction_type.value
        if isinstance(instruction_type, InstructionType)
        else str(instruction_type)
    )

    texts: dict[str, str] = {}
    untranslated: list[str] = []
    engine = "template"

    structured_kinds = {"MEDICATION", "APPOINTMENT", "REFERRAL", "TEST", "WARNING_SIGN"}

    if kind in structured_kinds:
        for lang in langs:
            if kind == "MEDICATION":
                sentence, faithful = _medication_sentence(payload, lang)
            elif kind in {"APPOINTMENT", "REFERRAL"}:
                sentence, faithful = _appointment_sentence(payload, lang, resolved_date_text)
            elif kind == "TEST":
                sentence, faithful = _test_sentence(payload, lang, resolved_date_text)
            else:
                sentence, faithful = _warning_sentence(payload, lang)
            if not faithful and lang != "en":
                note = LABELS["untranslated_note"][lang]
                sentence = f"{sentence} {note}".strip()
                untranslated.append(lang)
            texts[lang] = sentence
    else:
        # Free-text care instruction: try the model, otherwise keep the original.
        non_en = [lang for lang in langs if lang != "en"]
        model_output = _model_simplify(original_text, non_en) if non_en else None
        if model_output:
            engine = "gemini"
        for lang in langs:
            if lang == "en":
                texts[lang] = original_text.strip()
            elif model_output and lang in model_output:
                texts[lang] = model_output[lang]
            else:
                texts[lang] = f"{original_text.strip()} {LABELS['untranslated_note'][lang]}".strip()
                untranslated.append(lang)

    return SimplificationResult(
        texts=texts, engine=engine, untranslated_languages=sorted(set(untranslated))
    )


def detect_language(text: str) -> str | None:
    """Detect script or a Romanized greeting. Returns None when unsure."""
    if not text or not text.strip():
        return None
    stripped = text.strip()

    if any("஀" <= ch <= "௿" for ch in stripped):
        return Language.TA.value
    if any("ऀ" <= ch <= "ॿ" for ch in stripped):
        return Language.HI.value

    lowered = re.sub(r"[^a-z\s]", "", stripped.lower()).strip()
    first_words = " ".join(lowered.split()[:2])
    for greeting, lang in ROMANIZED_GREETINGS.items():
        if first_words == greeting or lowered.startswith(f"{greeting} "):
            return lang
    if lowered in ROMANIZED_GREETINGS:
        return ROMANIZED_GREETINGS[lowered]

    if re.search(r"[a-z]", lowered):
        return Language.EN.value
    return None
