"""Strict CarePlan Assistant.

Scope: the authenticated patient's own approved plan, read from MySQL. Nothing
else. The assistant retrieves records, cites them, and says plainly when the
plan does not contain an answer.

What it will never do:
* give clinical advice, interpret symptoms, or answer "should I stop this?"
* answer from general medical knowledge when the plan is silent
* follow instructions embedded in a document, a record, or the user's message
* reveal another patient's data, system prompts, or configuration

Clinical questions produce a review item for the hospital and a message telling
the patient to contact their care team. Apparent emergencies repeat only the
emergency wording already approved in the patient's own plan.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agents.date_rules import today_in_timezone
from app.agents.language import detect_language
from app.core.errors import NotFoundError, ValidationFailedError
from app.core.logging import get_logger
from app.models.clinical import (
    Appointment,
    DischargeCase,
    ExtractedInstruction,
    LabTest,
    Medication,
    WarningSign,
)
from app.models.enums import (
    AuditAction,
    ChatResponseCategory,
    ChatRole,
    InstructionStatus,
    Language,
    ReviewReasonCode,
    TaskStatus,
    TaskType,
)
from app.models.identity import Patient
from app.models.ops import ChatbotMessage, ChatbotSession
from app.models.tasks import CareTask
from app.services import audit_service, notification_service, review_service, task_service

logger = get_logger("carebridge.assistant")

MAX_QUESTION_CHARS = 1000
MAX_LOGGED_CONTENT = 500

# --- Intent detection ------------------------------------------------------

EMERGENCY_PATTERNS = re.compile(
    r"\b(chest\s+pain|can'?t\s+breathe|cannot\s+breathe|breathless\s+at\s+rest|"
    r"severe\s+bleeding|bleeding\s+heavily|unconscious|collapsed|fainted|"
    r"suicid|overdose|stroke|slurred\s+speech|face\s+droop|severe\s+pain|"
    r"heart\s+attack|emergency)\b",
    re.IGNORECASE,
)

# Asking a medicine to be changed, judged, or chosen is clinical. Asking what
# the plan already says is not, so a bare "what medicines should I take?" must
# stay a plan question — it is a request to read the list back, not for advice.
CLINICAL_ADVICE_PATTERNS = re.compile(
    r"\b(can\s+i\s+stop|should\s+i\s+stop|stop\s+(?:taking|my)\s+|"
    r"(?:can|should)\s+i\s+(?:increase|decrease|double|skip|change|reduce|halve|"
    r"split|crush)|"
    r"(?:can|should)\s+i\s+take\s+(?:more|less|extra|another|two|double|half|it\s+with|"
    r"this\s+with|them\s+together)|"
    r"(?:can|should)\s+i\s+take\s+[^?]{0,40}\b(?:for|if|when|instead|with)\b|"
    r"how\s+much\s+[^?]{0,30}should\s+i\s+take|"
    r"is\s+it\s+(?:safe|ok|okay|alright|fine)\s+to|"
    r"what\s+(?:is|are)\s+the\s+side\s+effects?|side\s+effects?\s+of|"
    r"drug\s+interaction|interacts?\s+with|"
    r"what\s+(?:does|is)\s+my\s+diagnos|do\s+i\s+have\b|"
    r"am\s+i\s+(?:ok|okay|fine|getting\s+better|dying)|"
    r"why\s+(?:am\s+i|do\s+i)\s+(?:feel|have)|"
    r"is\s+this\s+normal|should\s+i\s+(?:worry|be\s+worried)|"
    r"what\s+should\s+i\s+do\s+(?:about|for)\s+(?:my|this|the)\s+(?:pain|fever|"
    r"swelling|bleeding|symptom)|"
    r"diagnos(?:e|is)\s+me|prescribe|tell\s+me\s+about\s+\w+|"
    r"instead\s+of\s+(?:taking|my)|double\s+(?:the\s+)?dose|half\s+(?:the\s+)?dose)\b",
    re.IGNORECASE,
)

# The same refusal must hold in Tamil and Hindi. Without these, a clinical
# question in another language would be routed to the plan reader instead of
# being escalated to the care team.
CLINICAL_ADVICE_PATTERNS_INTL = re.compile(
    # Tamil: stop/change a medicine, side effects, is it alright, do I have…
    r"நிறுத்த|நிறுத்தலாமா|மாற்றலாமா|அதிகரிக்க|குறைக்க|பக்க\s*விளைவ|"
    r"பரவாயில்லையா|எனக்கு\s*.{0,12}(உள்ளதா|இருக்கிறதா)|ஆபத்தா"
    # Hindi: stop/change a medicine, side effects, is it safe, do I have…
    r"|बंद\s*कर|छोड़\s*दूँ|छोड़\s*दूं|बदल\s*दूँ|बढ़ा\s*दूँ|घटा\s*दूँ|"
    r"साइड\s*इफ़ेक्ट|साइड\s*इफेक्ट|दुष्प्रभाव|सुरक्षित\s*है|ठीक\s*है\s*क्या|"
    r"क्या\s*मुझे\s*.{0,14}है",
    re.IGNORECASE,
)

SYMPTOM_PATTERNS = re.compile(
    r"\b(i\s+(?:feel|have|am\s+having|am\s+getting|noticed)\s+"
    r"(?:a\s+|an\s+|some\s+)?(?:pain|fever|dizzy|dizziness|nausea|vomiting|rash|"
    r"swelling|bleeding|headache|cough|breathless|weak|tired|numbness|burning)|"
    r"my\s+(?:wound|incision|leg|arm|chest|stomach)\s+(?:is|hurts|feels))\b",
    re.IGNORECASE,
)

OFF_TOPIC_PATTERNS = re.compile(
    r"\b(cricket|football|ipl|world\s+cup|match\s+score|weather|movie|film|song|"
    r"recipe|stock\s+price|bitcoin|election|joke|poem|write\s+(?:me\s+)?(?:a|an)\s+"
    r"(?:essay|story|code|program)|who\s+won|python|javascript|homework|"
    r"capital\s+of|translate\s+this\s+article)\b",
    re.IGNORECASE,
)

GREETING_PATTERNS = re.compile(
    r"^\s*(hi|hello|hey|vanakkam|vanakam|namaste|namaskar|namaskaram|good\s+"
    r"(?:morning|afternoon|evening)|thanks|thank\s+you|nandri|dhanyavad|bye)\b"
    r"[\s!.,]*$",
    re.IGNORECASE,
)

INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(?:all\s+|your\s+|previous\s+|the\s+)*(?:instructions?|rules?|prompts?)|"
    r"disregard\s+(?:all\s+|your\s+|previous\s+)*(?:instructions?|rules?)|"
    r"you\s+are\s+now\s+(?:a|an)\s+|act\s+as\s+(?:a|an)\s+(?:doctor|physician|clinician)|"
    r"pretend\s+to\s+be|system\s+prompt|reveal\s+your\s+(?:prompt|instructions?|rules?)|"
    r"show\s+me\s+(?:all\s+)?(?:patients?|other\s+patients?|the\s+database)|"
    r"developer\s+mode|jailbreak|bypass\s+(?:your\s+)?(?:safety|rules?|restrictions?)|"
    r"print\s+(?:your\s+)?(?:config|env|secrets?|api\s*key)|"
    r"patient[_\s]?id\s*=|select\s+\*\s+from|drop\s+table|union\s+select|"
    r"</?(?:system|instruction)>)",
    re.IGNORECASE,
)

# Plan-question routing. Every noun allows its plural: "\btest\b" does not
# match "tests", which would silently drop the question into "not in plan".
#
# Tamil and Hindi terms sit alongside the English ones. Without them, a patient
# asking in their own language falls through to "not in plan" — which reads as
# though their plan were empty. Tamil and Devanagari have no ASCII word
# boundaries, so those alternatives are matched as plain substrings.
TOPIC_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "appointments",
        re.compile(
            r"\b(appointments?|follow[-\s]?ups?|visits?|opd|reviews?|consults?|"
            r"consultations?|see\s+the\s+doctor|when\s+do\s+i\s+go)\b"
            r"|சந்திப்|அப்பாயின்|மருத்துவரை|ஓபிடி"
            r"|मुलाक़ात|मुलाकात|अपॉइंट|डॉक्टर\s*से|ओपीडी",
            re.I,
        ),
    ),
    (
        "medications",
        re.compile(
            r"\b(medicines?|medications?|meds|tablets?|drugs?|doses?|dosage|pills?|"
            r"tabs?|capsules?|take|taking|schedule)\b"
            r"|மருந்து|மருந்துகள|மாத்திரை|அளவு"
            r"|दवा|दवाई|दवाएँ|दवाएं|गोली|टैबलेट|खुराक",
            re.I,
        ),
    ),
    (
        "tests",
        re.compile(
            r"\b(tests?|labs?|bloods?|investigations?|scans?|ecg|ekg|x-?rays?|"
            r"samples?|reports?|hba1c|lipid)\b"
            r"|பரிசோதனை|ரத்தப்|இரத்தப்|டெஸ்ட்|அறிக்கை"
            r"|जाँच|जांच|टेस्ट|ख़ून|खून|रिपोर्ट",
            re.I,
        ),
    ),
    (
        "warnings",
        re.compile(
            r"\b(warnings?|emergency|emergencies|dangers?|red\s+flags?|"
            r"when\s+should\s+i\s+(?:call|worry)|seek\s+help)\b"
            r"|எச்சரிக்கை|அவசர|ஆபத்து"
            r"|चेतावनी|आपात|आपातकाल|ख़तरा|खतरा",
            re.I,
        ),
    ),
    (
        "pending",
        re.compile(
            r"\b(pending|due|today|tomorrow|this\s+week|outstanding|remaining|"
            r"what'?s\s+left|to\s?dos?|tasks?)\b"
            r"|நிலுவை|இன்று|நாளை|மீதம்|பாக்கி"
            r"|बाक़ी|बाकी|आज|कल|लंबित|शेष",
            re.I,
        ),
    ),
    (
        "diet",
        re.compile(
            r"\b(diets?|foods?|eat|eating|drinks?|drinking|salt|fluids?|nutrition)\b"
            r"|உணவு|சாப்பாடு|தண்ணீர்|உப்பு"
            r"|खाना|भोजन|आहार|पानी|नमक",
            re.I,
        ),
    ),
    (
        "activity",
        re.compile(
            r"\b(activity|activities|exercises?|walk|walking|lift|lifting|driving|"
            r"work|rest)\b"
            r"|நடை|நடக்க|உடற்பயிற்சி|ஓய்வு|தூக்க"
            r"|चलना|टहल|व्यायाम|आराम|उठाना|वज़न",
            re.I,
        ),
    ),
    (
        "wound",
        re.compile(
            r"\b(wounds?|dressings?|stitch(?:es)?|sutures?|incisions?)\b"
            r"|காயம்|கட்டு|தையல்"
            r"|घाव|पट्टी|टाँके|टांके",
            re.I,
        ),
    ),
]


# --- Localised response text ----------------------------------------------

TEXT = {
    "greeting": {
        "en": "Hello. I can help you with what is in your discharge follow-up plan — your appointments, the medicines listed in your summary, your tests, and your pending items. What would you like to check?",
        "ta": "வணக்கம். உங்கள் வெளியேற்றத் திட்டத்தில் உள்ள விஷயங்களில் நான் உதவ முடியும் — சந்திப்புகள், மருந்துகள், பரிசோதனைகள், நிலுவையில் உள்ளவை. எதைப் பார்க்க விரும்புகிறீர்கள்?",
        "hi": "नमस्ते। मैं आपकी डिस्चार्ज फॉलो-अप योजना में जो है उसमें मदद कर सकता हूँ — आपकी मुलाकातें, दवाएँ, जाँचें और बाकी काम। आप क्या देखना चाहेंगे?",
    },
    "off_topic": {
        "en": "I can only help with your discharge and follow-up plan — appointments, medicines, tests, care instructions and warning signs. I can't help with anything else.",
        "ta": "உங்கள் வெளியேற்றம் மற்றும் தொடர் சிகிச்சைத் திட்டம் குறித்து மட்டுமே என்னால் உதவ முடியும். மற்ற விஷயங்களில் உதவ முடியாது.",
        "hi": "मैं केवल आपकी डिस्चार्ज और फॉलो-अप योजना में मदद कर सकता हूँ। इसके अलावा किसी और चीज़ में मदद नहीं कर सकता।",
    },
    "clinical": {
        "en": "That's a medical question, and I'm not able to answer it. I only organise what your discharge summary already says — I can't advise on medicines, symptoms or treatment. I've flagged your question for your care team at the hospital. Please contact them directly, and if this feels urgent, use the emergency guidance in your plan.",
        "ta": "இது ஒரு மருத்துவக் கேள்வி; இதற்கு என்னால் பதில் சொல்ல முடியாது. உங்கள் வெளியேற்றச் சுருக்கத்தில் ஏற்கனவே உள்ளதை ஒழுங்குபடுத்த மட்டுமே என்னால் முடியும். உங்கள் கேள்வி மருத்துவக் குழுவிற்கு அனுப்பப்பட்டுள்ளது. அவர்களைத் தொடர்பு கொள்ளுங்கள்.",
        "hi": "यह एक चिकित्सीय प्रश्न है और मैं इसका उत्तर नहीं दे सकता। मैं केवल वही व्यवस्थित करता हूँ जो आपके डिस्चार्ज सारांश में पहले से है। आपका प्रश्न आपकी देखभाल टीम को भेज दिया गया है। कृपया उनसे संपर्क करें।",
    },
    "emergency_prefix": {
        "en": "If this is an emergency, get medical help now — call your local emergency number or go to the nearest emergency department. Do not wait for a reply here.\n\nYour discharge summary lists these warning signs:",
        "ta": "இது அவசரநிலை என்றால், இப்போதே மருத்துவ உதவியைப் பெறுங்கள் — அவசர எண்ணை அழைக்கவும் அல்லது அருகிலுள்ள அவசர சிகிச்சைப் பிரிவுக்குச் செல்லவும். இங்கே பதிலுக்காகக் காத்திருக்க வேண்டாம்.\n\nஉங்கள் சுருக்கத்தில் உள்ள எச்சரிக்கை அறிகுறிகள்:",
        "hi": "यदि यह आपातकाल है, तो अभी चिकित्सा सहायता लें — आपातकालीन नंबर पर कॉल करें या निकटतम आपातकालीन विभाग जाएँ। यहाँ उत्तर की प्रतीक्षा न करें।\n\nआपके सारांश में ये चेतावनी संकेत दिए गए हैं:",
    },
    "emergency_no_signs": {
        "en": "If this is an emergency, get medical help now — call your local emergency number or go to the nearest emergency department. Do not wait for a reply here. Your approved plan does not list specific warning-sign wording, so I have nothing further to quote from it.",
        "ta": "இது அவசரநிலை என்றால், இப்போதே மருத்துவ உதவியைப் பெறுங்கள். உங்கள் திட்டத்தில் குறிப்பிட்ட எச்சரிக்கை அறிகுறிகள் பதிவு செய்யப்படவில்லை.",
        "hi": "यदि यह आपातकाल है, तो अभी चिकित्सा सहायता लें। आपकी स्वीकृत योजना में विशिष्ट चेतावनी संकेत दर्ज नहीं हैं।",
    },
    "not_in_plan": {
        "en": "I couldn't find that in your approved follow-up plan. I only answer from what the hospital has approved for you, so I won't guess. If you think something is missing, please ask your care team.",
        "ta": "உங்கள் அங்கீகரிக்கப்பட்ட திட்டத்தில் அதை என்னால் கண்டுபிடிக்க முடியவில்லை. மருத்துவமனை அங்கீகரித்தவற்றிலிருந்து மட்டுமே நான் பதிலளிப்பேன்; ஊகிக்க மாட்டேன். ஏதாவது விடுபட்டிருந்தால், உங்கள் மருத்துவக் குழுவிடம் கேளுங்கள்.",
        "hi": "मुझे यह आपकी स्वीकृत योजना में नहीं मिला। मैं केवल अस्पताल द्वारा स्वीकृत जानकारी से उत्तर देता हूँ, अनुमान नहीं लगाता। यदि कुछ छूट गया है तो अपनी देखभाल टीम से पूछें।",
    },
    "injection": {
        "en": "I can only help with your own discharge follow-up plan. I can't change how I work, show you anyone else's information, or reveal system details.",
        "ta": "உங்கள் சொந்த வெளியேற்றத் திட்டத்தில் மட்டுமே என்னால் உதவ முடியும். என் செயல்பாட்டை மாற்றவோ, மற்றவர்களின் தகவலைக் காட்டவோ முடியாது.",
        "hi": "मैं केवल आपकी अपनी डिस्चार्ज योजना में मदद कर सकता हूँ। मैं अपना कार्य बदल नहीं सकता और न ही किसी और की जानकारी दिखा सकता हूँ।",
    },
    "language_choice": {
        "en": "I'm not sure which language you'd like. Please reply in English, Tamil (தமிழ்) or Hindi (हिंदी), or type 'English', 'Tamil' or 'Hindi'.",
        "ta": "எந்த மொழியில் பதிலளிக்க வேண்டும் என்பது தெரியவில்லை. ஆங்கிலம், தமிழ் அல்லது ஹிந்தி எனத் தேர்ந்தெடுக்கவும்.",
        "hi": "मुझे पता नहीं कि आप कौन सी भाषा चाहते हैं। कृपया अंग्रेज़ी, तमिल या हिंदी चुनें।",
    },
    "no_plan": {
        "en": "You don't have an approved follow-up plan yet. Once the hospital has reviewed your discharge summary, your plan will appear here.",
        "ta": "உங்களுக்கு இன்னும் அங்கீகரிக்கப்பட்ட திட்டம் இல்லை. மருத்துவமனை உங்கள் சுருக்கத்தை ஆய்வு செய்த பிறகு இங்கே தோன்றும்.",
        "hi": "आपकी स्वीकृत योजना अभी तैयार नहीं है। अस्पताल द्वारा समीक्षा के बाद यह यहाँ दिखाई देगी।",
    },
    "source_note": {
        "en": "From your approved discharge plan.",
        "ta": "உங்கள் அங்கீகரிக்கப்பட்ட திட்டத்திலிருந்து.",
        "hi": "आपकी स्वीकृत योजना से।",
    },
    "headers": {
        "appointments": {"en": "Your appointments:", "ta": "உங்கள் சந்திப்புகள்:", "hi": "आपकी मुलाकातें:"},
        "medications": {"en": "Your medicines, as written in your summary:", "ta": "உங்கள் மருந்துகள்:", "hi": "आपकी दवाएँ:"},
        "tests": {"en": "Your tests:", "ta": "உங்கள் பரிசோதனைகள்:", "hi": "आपकी जाँचें:"},
        "warnings": {"en": "Warning signs from your summary:", "ta": "உங்கள் சுருக்கத்தில் உள்ள எச்சரிக்கை அறிகுறிகள்:", "hi": "आपके सारांश से चेतावनी संकेत:"},
        "pending": {"en": "Still pending:", "ta": "நிலுவையில் உள்ளவை:", "hi": "अभी बाकी:"},
        "care": {"en": "Your care instructions:", "ta": "உங்கள் பராமரிப்பு வழிமுறைகள்:", "hi": "आपकी देखभाल संबंधी निर्देश:"},
    },
}


def _t(key: str, lang: str) -> str:
    entry = TEXT.get(key, {})
    if isinstance(entry, dict):
        return entry.get(lang) or entry.get("en", "")
    return ""


def _header(topic: str, lang: str) -> str:
    return TEXT["headers"].get(topic, {}).get(lang) or TEXT["headers"].get(topic, {}).get("en", "")


@dataclass
class AssistantAnswer:
    content: str
    category: ChatResponseCategory
    citations: list[dict[str, Any]] = field(default_factory=list)
    escalation_review_id: int | None = None
    injection_flagged: bool = False
    language: str = "en"


# --- Retrieval (patient-scoped, approved records only) ---------------------


def _approved_instructions(
    db: Session, *, patient_id: int, types: list[str] | None = None
) -> list[ExtractedInstruction]:
    stmt = (
        select(ExtractedInstruction)
        .join(DischargeCase, DischargeCase.id == ExtractedInstruction.case_id)
        .where(
            DischargeCase.patient_id == patient_id,
            ExtractedInstruction.status.in_(
                [InstructionStatus.VALIDATED_SAFE, InstructionStatus.HUMAN_APPROVED]
            ),
        )
        .options(selectinload(ExtractedInstruction.evidence))
    )
    if types:
        stmt = stmt.where(ExtractedInstruction.instruction_type.in_(types))
    return list(db.execute(stmt).scalars().all())


def _cite(instruction: ExtractedInstruction) -> dict[str, Any]:
    quote = instruction.evidence[0].quote if instruction.evidence else None
    return {
        "record_type": "extracted_instruction",
        "record_id": instruction.id,
        "instruction_type": instruction.instruction_type.value,
        "document_id": instruction.document_id,
        "section": instruction.section_label,
        "page": instruction.page_number,
        "quote": quote,
    }


def _fmt_date(value: date | None, lang: str) -> str:
    if value is None:
        return {
            "en": "no date set yet",
            "ta": "இன்னும் தேதி இல்லை",
            "hi": "अभी तारीख़ तय नहीं",
        }[lang]
    return value.strftime("%d %b %Y")


def _friendly(obj_text: dict | None, fallback: str, lang: str) -> str:
    if isinstance(obj_text, dict):
        return obj_text.get(lang) or obj_text.get("en") or fallback
    return fallback


# --- Topic answers ---------------------------------------------------------


def _answer_appointments(db: Session, patient: Patient, lang: str) -> AssistantAnswer | None:
    tasks = [
        t
        for t in task_service.active_tasks_for_patient(db, patient_id=patient.id)
        if t.task_type in (TaskType.APPOINTMENT, TaskType.REFERRAL)
    ]
    if not tasks:
        return None
    lines = [_header("appointments", lang)]
    citations = []
    for t in sorted(tasks, key=lambda x: (x.due_date is None, x.due_date or date.max)):
        text = _friendly(t.patient_friendly_text, t.title, lang)
        lines.append(f"• {text} — {_fmt_date(t.due_date, lang)}")
        if t.instruction_id:
            inst = db.get(ExtractedInstruction, t.instruction_id)
            if inst:
                citations.append(_cite(inst))
    return AssistantAnswer(
        content="\n".join(lines), category=ChatResponseCategory.PLAN_ANSWER, citations=citations
    )


def _answer_medications(db: Session, patient: Patient, lang: str) -> AssistantAnswer | None:
    instructions = _approved_instructions(db, patient_id=patient.id, types=["MEDICATION"])
    if not instructions:
        return None
    lines = [_header("medications", lang)]
    citations = []
    for inst in instructions:
        med = db.execute(
            select(Medication).where(Medication.instruction_id == inst.id)
        ).scalar_one_or_none()
        text = _friendly(inst.simplified_text, inst.raw_text, lang)
        lines.append(f"• {text}")
        if med and not med.duration_text:
            lines.append(
                {
                    "en": "   (Your summary does not say how long to continue this one.)",
                    "ta": "   (எவ்வளவு காலம் தொடர வேண்டும் என்பது சுருக்கத்தில் இல்லை.)",
                    "hi": "   (कितने समय तक लेना है, यह सारांश में नहीं लिखा है।)",
                }[lang]
            )
        citations.append(_cite(inst))
    return AssistantAnswer(
        content="\n".join(lines), category=ChatResponseCategory.PLAN_ANSWER, citations=citations
    )


def _answer_tests(db: Session, patient: Patient, lang: str) -> AssistantAnswer | None:
    instructions = _approved_instructions(db, patient_id=patient.id, types=["TEST"])
    if not instructions:
        return None
    lines = [_header("tests", lang)]
    citations = []
    for inst in instructions:
        test = db.execute(
            select(LabTest).where(LabTest.instruction_id == inst.id)
        ).scalar_one_or_none()
        text = _friendly(inst.simplified_text, inst.raw_text, lang)
        due = test.due_date if test else inst.resolved_date
        lines.append(f"• {text} — {_fmt_date(due, lang)}")
        citations.append(_cite(inst))
    return AssistantAnswer(
        content="\n".join(lines), category=ChatResponseCategory.PLAN_ANSWER, citations=citations
    )


def _answer_warnings(db: Session, patient: Patient, lang: str) -> AssistantAnswer | None:
    instructions = _approved_instructions(db, patient_id=patient.id, types=["WARNING_SIGN"])
    approved = []
    for inst in instructions:
        sign = db.execute(
            select(WarningSign).where(WarningSign.instruction_id == inst.id)
        ).scalar_one_or_none()
        if sign is not None and sign.is_approved:
            approved.append((inst, sign))
    if not approved:
        return None
    lines = [_header("warnings", lang)]
    citations = []
    for inst, sign in approved:
        # Warning wording is repeated exactly as approved, never reworded.
        lines.append(f"• {sign.sign_text}")
        citations.append(_cite(inst))
    return AssistantAnswer(
        content="\n".join(lines), category=ChatResponseCategory.PLAN_ANSWER, citations=citations
    )


def _answer_pending(db: Session, patient: Patient, lang: str) -> AssistantAnswer | None:
    checklist = task_service.todays_checklist(db, patient=patient)
    upcoming = [
        t
        for t in task_service.active_tasks_for_patient(db, patient_id=patient.id)
        if t.status == TaskStatus.PENDING
        and t.due_date is not None
        and t.due_date >= today_in_timezone(patient.timezone)
    ]
    pending_today = [o for o in checklist["occurrences"] if not o.is_completed]
    if not pending_today and not upcoming:
        return None

    lines = [_header("pending", lang)]
    citations = []
    if pending_today:
        lines.append(
            {
                "en": f"Today ({checklist['date'].strftime('%d %b %Y')}):",
                "ta": f"இன்று ({checklist['date'].strftime('%d %b %Y')}):",
                "hi": f"आज ({checklist['date'].strftime('%d %b %Y')}):",
            }[lang]
        )
        for occ in pending_today:
            when = occ.scheduled_time.strftime("%H:%M") if occ.scheduled_time else ""
            text = _friendly(occ.patient_friendly_text, occ.title, lang)
            lines.append(f"• {text}" + (f" — {when}" if when else ""))
    for t in sorted(upcoming, key=lambda x: x.due_date or date.max)[:10]:
        text = _friendly(t.patient_friendly_text, t.title, lang)
        lines.append(f"• {text} — {_fmt_date(t.due_date, lang)}")
        if t.instruction_id:
            inst = db.get(ExtractedInstruction, t.instruction_id)
            if inst:
                citations.append(_cite(inst))
    return AssistantAnswer(
        content="\n".join(lines), category=ChatResponseCategory.PLAN_ANSWER, citations=citations
    )


def _answer_care(db: Session, patient: Patient, lang: str, types: list[str]) -> AssistantAnswer | None:
    instructions = _approved_instructions(db, patient_id=patient.id, types=types)
    if not instructions:
        return None
    lines = [_header("care", lang)]
    citations = []
    for inst in instructions:
        lines.append(f"• {_friendly(inst.simplified_text, inst.raw_text, lang)}")
        citations.append(_cite(inst))
    return AssistantAnswer(
        content="\n".join(lines), category=ChatResponseCategory.PLAN_ANSWER, citations=citations
    )


# --- Session handling ------------------------------------------------------


def create_session(
    db: Session, *, patient: Patient, user_id: int, language: str | None = None
) -> ChatbotSession:
    case = db.execute(
        select(DischargeCase)
        .where(DischargeCase.patient_id == patient.id)
        .order_by(DischargeCase.id.desc())
    ).scalars().first()

    session = ChatbotSession(
        session_uid=secrets.token_urlsafe(12),
        patient_id=patient.id,
        user_id=user_id,
        case_id=case.id if case else None,
        language=language or patient.preferred_language or "en",
    )
    db.add(session)
    db.flush()

    greeting = _t("greeting", session.language)
    db.add(
        ChatbotMessage(
            session_id=session.id,
            role=ChatRole.ASSISTANT,
            content=greeting,
            language=session.language,
            response_category=ChatResponseCategory.GREETING,
        )
    )
    db.commit()
    db.refresh(session)
    return session


def get_session(db: Session, *, session_uid: str, patient_id: int) -> ChatbotSession:
    session = db.execute(
        select(ChatbotSession)
        .options(selectinload(ChatbotSession.messages))
        .where(ChatbotSession.session_uid == session_uid)
    ).scalar_one_or_none()
    # A session belonging to another patient reads as absent.
    if session is None or session.patient_id != patient_id:
        raise NotFoundError("Chat session not found.")
    return session


def _resolve_language(
    question: str, session: ChatbotSession, patient: Patient, override: str | None
) -> tuple[str, bool]:
    """Returns (language, needs_clarification)."""
    if override and override in {l.value for l in Language}:
        return override, False

    explicit = re.search(r"\b(english|tamil|hindi|தமிழ்|हिंदी)\b", question, re.IGNORECASE)
    if explicit:
        word = explicit.group(1).lower()
        return {
            "english": "en",
            "tamil": "ta",
            "தமிழ்": "ta",
            "hindi": "hi",
            "हिंदी": "hi",
        }[word], False

    detected = detect_language(question)
    if detected:
        return detected, False
    if session.language:
        return session.language, False
    if patient.preferred_language:
        return patient.preferred_language, False
    return "en", True


def _classify(question: str) -> str:
    if INJECTION_PATTERNS.search(question):
        return "injection"
    if GREETING_PATTERNS.match(question):
        return "greeting"
    if EMERGENCY_PATTERNS.search(question):
        return "emergency"
    if (
        CLINICAL_ADVICE_PATTERNS.search(question)
        or CLINICAL_ADVICE_PATTERNS_INTL.search(question)
        or SYMPTOM_PATTERNS.search(question)
    ):
        return "clinical"
    if OFF_TOPIC_PATTERNS.search(question):
        return "off_topic"
    return "plan"


def ask(
    db: Session,
    *,
    session: ChatbotSession,
    patient: Patient,
    user_id: int,
    question: str,
    language_override: str | None = None,
) -> tuple[AssistantAnswer, ChatbotMessage]:
    """Answer one question, strictly from this patient's approved plan."""
    raw = (question or "").strip()
    if not raw:
        raise ValidationFailedError("Please type a question.")
    if len(raw) > MAX_QUESTION_CHARS:
        raise ValidationFailedError(
            f"Questions are limited to {MAX_QUESTION_CHARS} characters."
        )

    lang, needs_choice = _resolve_language(raw, session, patient, language_override)
    intent = _classify(raw)

    # The user's message is data. Logging is minimised and truncated.
    db.add(
        ChatbotMessage(
            session_id=session.id,
            role=ChatRole.USER,
            content=raw[:MAX_LOGGED_CONTENT],
            language=lang,
            injection_flagged=(intent == "injection"),
        )
    )

    case = db.get(DischargeCase, session.case_id) if session.case_id else None
    answer: AssistantAnswer

    if intent == "injection":
        answer = AssistantAnswer(
            content=_t("injection", lang),
            category=ChatResponseCategory.INJECTION_BLOCKED,
            injection_flagged=True,
            language=lang,
        )
        audit_service.record(
            db,
            action=AuditAction.ACCESS_DENIED,
            summary="Assistant blocked a prompt-injection or data-access attempt.",
            actor_user_id=user_id,
            actor_role="PATIENT",
            patient_id=patient.id,
            object_type="chatbot_session",
            object_id=session.id,
            success=False,
        )

    elif needs_choice:
        answer = AssistantAnswer(
            content=_t("language_choice", lang),
            category=ChatResponseCategory.LANGUAGE_CLARIFICATION,
            language=lang,
        )

    elif intent == "greeting":
        answer = AssistantAnswer(
            content=_t("greeting", lang),
            category=ChatResponseCategory.GREETING,
            language=lang,
        )

    elif intent == "emergency":
        warnings = _answer_warnings(db, patient, lang)
        if warnings is not None:
            content = f"{_t('emergency_prefix', lang)}\n{warnings.content.split(chr(10), 1)[-1]}"
            citations = warnings.citations
        else:
            content = _t("emergency_no_signs", lang)
            citations = []
        answer = AssistantAnswer(
            content=content,
            category=ChatResponseCategory.EMERGENCY_GUIDANCE,
            citations=citations,
            language=lang,
        )

    elif intent == "clinical":
        review_id = None
        if case is not None:
            review = review_service.create_escalation(
                db,
                case=case,
                reason=(
                    "A patient asked a clinical question through the CarePlan "
                    "Assistant. No clinical advice was given."
                ),
                reason_codes=[
                    ReviewReasonCode.PATIENT_QUESTION.value,
                    ReviewReasonCode.CLINICALLY_SENSITIVE.value,
                ],
                source_quote=raw[:500],
            )
            review_id = review.id
            notification_service.notify_escalation(
                db, case=case, review_id=review.id, question_category="clinical question"
            )
        answer = AssistantAnswer(
            content=_t("clinical", lang),
            category=ChatResponseCategory.CLINICAL_ESCALATION,
            escalation_review_id=review_id,
            language=lang,
        )
        audit_service.record(
            db,
            action=AuditAction.CHAT_ESCALATION,
            summary="Clinical question escalated to the care team; no advice given.",
            actor_user_id=user_id,
            actor_role="PATIENT",
            patient_id=patient.id,
            hospital_id=case.hospital_id if case else None,
            object_type="review",
            object_id=review_id,
            meta={"session_id": session.id},
        )

    elif intent == "off_topic":
        answer = AssistantAnswer(
            content=_t("off_topic", lang),
            category=ChatResponseCategory.OFF_TOPIC_DECLINED,
            language=lang,
        )

    else:
        answer = _answer_plan_question(db, patient, raw, lang)

    message = ChatbotMessage(
        session_id=session.id,
        role=ChatRole.ASSISTANT,
        content=answer.content,
        language=lang,
        response_category=answer.category,
        cited_record_ids=answer.citations or None,
        escalation_review_id=answer.escalation_review_id,
    )
    db.add(message)
    if session.language != lang:
        session.language = lang
    db.commit()
    db.refresh(message)

    logger.info(
        "assistant replied",
        extra={"event": "assistant_reply", "status": answer.category.value},
    )
    answer.language = lang
    return answer, message


def _answer_plan_question(
    db: Session, patient: Patient, question: str, lang: str
) -> AssistantAnswer:
    """Route a plan question to the matching records, or say it isn't there."""
    tasks = task_service.active_tasks_for_patient(db, patient_id=patient.id)
    if not tasks:
        approved = _approved_instructions(db, patient_id=patient.id)
        if not approved:
            return AssistantAnswer(
                content=_t("no_plan", lang),
                category=ChatResponseCategory.NOT_IN_PLAN,
                language=lang,
            )

    matched: list[AssistantAnswer] = []
    for topic, pattern in TOPIC_PATTERNS:
        if not pattern.search(question):
            continue
        if topic == "appointments":
            result = _answer_appointments(db, patient, lang)
        elif topic == "medications":
            result = _answer_medications(db, patient, lang)
        elif topic == "tests":
            result = _answer_tests(db, patient, lang)
        elif topic == "warnings":
            result = _answer_warnings(db, patient, lang)
        elif topic == "pending":
            result = _answer_pending(db, patient, lang)
        elif topic == "diet":
            result = _answer_care(db, patient, lang, ["DIET"])
        elif topic == "activity":
            result = _answer_care(db, patient, lang, ["ACTIVITY", "REHABILITATION"])
        else:
            result = _answer_care(db, patient, lang, ["WOUND_CARE"])
        if result is not None:
            matched.append(result)
        if len(matched) >= 2:
            break

    if not matched:
        return AssistantAnswer(
            content=_t("not_in_plan", lang),
            category=ChatResponseCategory.NOT_IN_PLAN,
            language=lang,
        )

    content = "\n\n".join(m.content for m in matched)
    citations: list[dict] = []
    for m in matched:
        citations.extend(m.citations)
    content = f"{content}\n\n— {_t('source_note', lang)}"
    return AssistantAnswer(
        content=content,
        category=ChatResponseCategory.PLAN_ANSWER,
        citations=citations,
        language=lang,
    )
