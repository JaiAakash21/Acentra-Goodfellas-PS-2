/**
 * UI strings in English, Tamil and Hindi.
 *
 * This file translates the *interface*. Clinical content is never translated
 * here — it arrives from the API already rewritten by the patient-friendly
 * language agent, with the original wording kept alongside it.
 */

import type { LanguageCode } from "@/types/api";

export const LANGUAGES: Array<{ code: LanguageCode; label: string; native: string }> = [
  { code: "en", label: "English", native: "English" },
  { code: "ta", label: "Tamil", native: "தமிழ்" },
  { code: "hi", label: "Hindi", native: "हिंदी" },
];

type Dict = Record<string, string>;

const en: Dict = {
  appName: "CareBridge",
  tagline: "Discharge follow-up, organised and traceable",
  syntheticBadge: "Synthetic data",
  signIn: "Sign in",
  signOut: "Sign out",
  email: "Email",
  password: "Password",
  loading: "Loading…",
  retry: "Try again",
  close: "Close",
  cancel: "Cancel",
  save: "Save",
  myPlan: "My plan",
  overview: "Overview",
  timeline: "Follow-up timeline",
  todaysChecklist: "Today's checklist",
  calendar: "Calendar",
  assistant: "CarePlan Assistant",
  progress: "Progress",
  allItems: "All",
  pending: "Pending",
  completed: "Completed",
  appointments: "Appointments",
  tests: "Tests",
  medicines: "Medicines & care",
  noTasks: "Nothing here yet.",
  noTasksToday: "Nothing is scheduled for today.",
  markDone: "Mark as done",
  done: "Done",
  viewEvidence: "Where this came from",
  evidenceTitle: "Source evidence",
  originalWording: "Original wording from your summary",
  simplifiedWording: "In plain language",
  warningSignsTitle: "Call for help if you notice",
  warningSignsNote:
    "This wording is copied from your discharge summary. It has not been reworded.",
  pendingReview: "items are with the hospital for review",
  pendingReviewNote:
    "Anything that was unclear is not shown as a task until a clinician checks it.",
  dueOn: "Due",
  noDateYet: "No date set yet",
  recurring: "Repeats",
  selfReportNote:
    "Ticking an item records that you did it. It does not change any medical instruction.",
  askPlaceholder: "Ask about your appointments, medicines or tests…",
  send: "Send",
  assistantScope:
    "This assistant only reads your approved follow-up plan. It does not give medical advice.",
  diagnosis: "Diagnosis",
  dischargeDate: "Discharge date",
  hospital: "Hospital",
  patientId: "Patient ID",
  language: "Language",
};

const ta: Dict = {
  appName: "CareBridge",
  tagline: "வெளியேற்றத் தொடர் சிகிச்சை, ஒழுங்காகவும் சான்றுடனும்",
  syntheticBadge: "செயற்கைத் தரவு",
  signIn: "உள்நுழைய",
  signOut: "வெளியேறு",
  email: "மின்னஞ்சல்",
  password: "கடவுச்சொல்",
  loading: "ஏற்றுகிறது…",
  retry: "மீண்டும் முயற்சி",
  close: "மூடு",
  cancel: "ரத்து",
  save: "சேமி",
  myPlan: "என் திட்டம்",
  overview: "சுருக்கம்",
  timeline: "தொடர் சிகிச்சை காலவரிசை",
  todaysChecklist: "இன்றைய பட்டியல்",
  calendar: "நாட்காட்டி",
  assistant: "CarePlan உதவியாளர்",
  progress: "முன்னேற்றம்",
  allItems: "அனைத்தும்",
  pending: "நிலுவையில்",
  completed: "முடிந்தது",
  appointments: "சந்திப்புகள்",
  tests: "பரிசோதனைகள்",
  medicines: "மருந்துகள் & பராமரிப்பு",
  noTasks: "இன்னும் எதுவும் இல்லை.",
  noTasksToday: "இன்றைக்கு எதுவும் திட்டமிடப்படவில்லை.",
  markDone: "முடிந்ததாகக் குறி",
  done: "முடிந்தது",
  viewEvidence: "இது எங்கிருந்து வந்தது",
  evidenceTitle: "மூலச் சான்று",
  originalWording: "உங்கள் சுருக்கத்தில் உள்ள அசல் வாசகம்",
  simplifiedWording: "எளிய மொழியில்",
  warningSignsTitle: "இவற்றைக் கவனித்தால் உதவி கேளுங்கள்",
  warningSignsNote:
    "இந்த வாசகம் உங்கள் வெளியேற்றச் சுருக்கத்திலிருந்து அப்படியே எடுக்கப்பட்டது.",
  pendingReview: "உருப்படிகள் மருத்துவமனை ஆய்வில் உள்ளன",
  pendingReviewNote:
    "தெளிவில்லாதவை, மருத்துவர் சரிபார்க்கும் வரை பணியாகக் காட்டப்படாது.",
  dueOn: "தேதி",
  noDateYet: "இன்னும் தேதி இல்லை",
  recurring: "மீண்டும்",
  selfReportNote:
    "குறியிடுவது நீங்கள் செய்ததைப் பதிவு செய்கிறது. எந்த மருத்துவ வழிமுறையையும் மாற்றாது.",
  askPlaceholder: "உங்கள் சந்திப்புகள், மருந்துகள் பற்றிக் கேளுங்கள்…",
  send: "அனுப்பு",
  assistantScope:
    "இந்த உதவியாளர் உங்கள் அங்கீகரிக்கப்பட்ட திட்டத்தை மட்டுமே படிக்கும். மருத்துவ ஆலோசனை வழங்காது.",
  diagnosis: "நோய் கண்டறிதல்",
  dischargeDate: "வெளியேற்ற தேதி",
  hospital: "மருத்துவமனை",
  patientId: "நோயாளி ID",
  language: "மொழி",
};

const hi: Dict = {
  appName: "CareBridge",
  tagline: "डिस्चार्ज फॉलो-अप, व्यवस्थित और प्रमाण सहित",
  syntheticBadge: "सिंथेटिक डेटा",
  signIn: "साइन इन",
  signOut: "साइन आउट",
  email: "ईमेल",
  password: "पासवर्ड",
  loading: "लोड हो रहा है…",
  retry: "पुनः प्रयास",
  close: "बंद करें",
  cancel: "रद्द",
  save: "सहेजें",
  myPlan: "मेरी योजना",
  overview: "अवलोकन",
  timeline: "फॉलो-अप समयरेखा",
  todaysChecklist: "आज की सूची",
  calendar: "कैलेंडर",
  assistant: "CarePlan सहायक",
  progress: "प्रगति",
  allItems: "सभी",
  pending: "बाकी",
  completed: "पूर्ण",
  appointments: "मुलाकातें",
  tests: "जाँचें",
  medicines: "दवाएँ और देखभाल",
  noTasks: "अभी कुछ नहीं है।",
  noTasksToday: "आज के लिए कुछ निर्धारित नहीं है।",
  markDone: "पूर्ण चिह्नित करें",
  done: "पूर्ण",
  viewEvidence: "यह कहाँ से आया",
  evidenceTitle: "स्रोत प्रमाण",
  originalWording: "आपके सारांश का मूल वाक्य",
  simplifiedWording: "सरल भाषा में",
  warningSignsTitle: "ये दिखें तो मदद लें",
  warningSignsNote:
    "यह वाक्य आपके डिस्चार्ज सारांश से ज्यों का त्यों लिया गया है।",
  pendingReview: "आइटम अस्पताल की समीक्षा में हैं",
  pendingReviewNote:
    "जो अस्पष्ट था वह चिकित्सक की जाँच तक कार्य के रूप में नहीं दिखाया जाता।",
  dueOn: "तारीख़",
  noDateYet: "अभी तारीख़ तय नहीं",
  recurring: "दोहराव",
  selfReportNote:
    "चिह्नित करना यह दर्ज करता है कि आपने किया। यह किसी चिकित्सा निर्देश को नहीं बदलता।",
  askPlaceholder: "अपनी मुलाकातों, दवाओं या जाँचों के बारे में पूछें…",
  send: "भेजें",
  assistantScope:
    "यह सहायक केवल आपकी स्वीकृत योजना पढ़ता है। यह चिकित्सीय सलाह नहीं देता।",
  diagnosis: "निदान",
  dischargeDate: "डिस्चार्ज तारीख़",
  hospital: "अस्पताल",
  patientId: "रोगी ID",
  language: "भाषा",
};

const DICTS: Record<LanguageCode, Dict> = { en, ta, hi };

export function t(key: string, lang: LanguageCode = "en"): string {
  return DICTS[lang]?.[key] ?? en[key] ?? key;
}

/** Pick the right localisation from an API payload, falling back to English. */
export function pickText(
  texts: Record<string, string> | null | undefined,
  lang: LanguageCode,
  fallback: string,
): string {
  if (!texts) return fallback;
  return texts[lang] ?? texts.en ?? fallback;
}

export function isLanguageCode(value: string): value is LanguageCode {
  return value === "en" || value === "ta" || value === "hi";
}
