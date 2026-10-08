module.exports = [
(()=>{"use strict";return[
"[project]/src/locales/LanguageContext.tsx [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "LanguageProvider",
    ()=>LanguageProvider,
    "useLanguage",
    ()=>useLanguage
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react-jsx-dev-runtime.js [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/server/route-modules/app-page/vendored/ssr/react.js [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$en$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/locales/en.ts [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$ta$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/locales/ta.ts [app-ssr] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$hi$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/src/locales/hi.ts [app-ssr] (ecmascript)");
'use client';
;
;
;
;
;
const translations = {
    EN: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$en$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["en"],
    TA: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$ta$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["ta"],
    HI: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$hi$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["hi"]
};
const LanguageContext = /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["createContext"])({
    language: 'EN',
    setLanguage: ()=>{},
    t: __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$en$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["en"]
});
const LanguageProvider = ({ children })=>{
    const [language, setLanguage] = (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useState"])('EN');
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2d$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["jsxDEV"])(LanguageContext.Provider, {
        value: {
            language,
            setLanguage,
            t: translations[language] || __TURBOPACK__imported__module__$5b$project$5d2f$src$2f$locales$2f$en$2e$ts__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["en"]
        },
        children: children
    }, void 0, false, {
        fileName: "[project]/src/locales/LanguageContext.tsx",
        lineNumber: 32,
        columnNumber: 5
    }, ("TURBOPACK compile-time value", void 0));
};
const useLanguage = ()=>(0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$server$2f$route$2d$modules$2f$app$2d$page$2f$vendored$2f$ssr$2f$react$2e$js__$5b$app$2d$ssr$5d$__$28$ecmascript$29$__["useContext"])(LanguageContext);
}),
"[project]/src/locales/en.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "en",
    ()=>en
]);
const en = {
    brand: 'CareBridge',
    tagline: 'Your Discharge. Our Support.',
    dashboard: 'Dashboard',
    myCarePlan: 'My Care Plan',
    timeline: 'Timeline',
    tasks: 'Tasks',
    calendar: 'Calendar',
    medications: 'Medications',
    testsAndAppointments: 'Tests & Appointments',
    assistant: 'Assistant',
    comingSoon: 'Coming Soon',
    haveQuestion: 'Have a question?',
    askCarePlanAssistant: 'Ask CarePlan Assistant',
    patientDischargePortal: 'Patient Discharge Portal',
    welcomeBack: 'Welcome back',
    diagnosis: 'Diagnosis',
    dischargedOn: 'Discharged on',
    overallCarePlanProgress: 'Overall Care Plan Progress',
    completed: 'Completed',
    pending: 'Pending',
    underReview: 'Under Review',
    criticalWarningsTitle: 'Critical Warning Signs — Immediate Emergency Action',
    criticalWarningsSubtitle: 'If you experience any of the following symptoms noted in your discharge summary, seek immediate emergency care:',
    emergencyLine: 'Emergency Line: 108 / 112',
    followUpTimelineJourney: 'Follow-Up Timeline Journey',
    chronologicalMilestones: 'Chronological clinical milestones after discharge',
    viewFullTimeline: 'View Full Timeline',
    actionableFollowUpTasks: 'Actionable Follow-Up Tasks',
    verifiedCitationsSub: 'Each task is verified with exact clinical citations and evidence',
    filters: {
        all: 'ALL',
        pending: 'PENDING',
        completed: 'COMPLETED',
        needsReview: 'NEEDS REVIEW',
        appointment: 'APPOINTMENT',
        test: 'TEST'
    },
    sourceEvidence: 'Source Evidence',
    nearbyProvider: 'Nearby Provider',
    markDone: 'Mark Done',
    followUpCalendar: 'Follow-up Calendar',
    tasksForDate: 'Tasks for',
    todaysTasks: "Today's Tasks",
    morning: 'Morning',
    afternoon: 'Afternoon',
    evening: 'Evening',
    night: 'Night',
    clinicalSourceEvidence: 'Clinical Source Evidence',
    verifiedExtractionLineage: 'Verified extraction lineage from discharge summary',
    exactVerbatimCitation: 'Exact Verbatim Citation',
    validatedBySafetyAgent: 'Validated by Safety Agent. Grounded in clinical documentation.',
    providerMatching: 'Nearby Provider Match',
    informationalNotice: 'Informational provider match only — not an appointment booking.',
    close: 'Close'
};
}),
"[project]/src/locales/hi.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "hi",
    ()=>hi
]);
const hi = {
    brand: 'CareBridge',
    tagline: 'आपका डिस्चार्ज। हमारा सहयोग।',
    dashboard: 'डैशबोर्ड',
    myCarePlan: 'मेरी देखभाल योजना',
    timeline: 'समय-रेखा',
    tasks: 'कार्य',
    calendar: 'कैलेंडर',
    medications: 'दवाइयां',
    testsAndAppointments: 'परीक्षण और नियुक्तियां',
    assistant: 'सहायक',
    comingSoon: 'शीघ्र उपलब्ध',
    haveQuestion: 'कोई प्रश्न है?',
    askCarePlanAssistant: 'केयरप्लान सहायक से पूछें',
    patientDischargePortal: 'मरीज़ डिस्चार्ज पोर्टल',
    welcomeBack: 'पुनः स्वागत है',
    diagnosis: 'निदान',
    dischargedOn: 'डिस्चार्ज की तिथि',
    overallCarePlanProgress: 'कुल देखभाल योजना प्रगति',
    completed: 'पूर्ण',
    pending: 'लंबित',
    underReview: 'समीक्षाधीन',
    criticalWarningsTitle: 'महत्वपूर्ण चेतावनी संकेत — तत्काल आपातकालीन कार्रवाई',
    criticalWarningsSubtitle: 'यदि आपको डिस्चार्ज सारांश में उल्लिखित निम्नलिखित लक्षणों में से कोई भी अनुभव हो, तो तुरंत आपातकालीन देखभाल लें:',
    emergencyLine: 'आपातकालीन हेल्पलाइन: 108 / 112',
    followUpTimelineJourney: 'फॉलो-अप टाइमलाइन यात्रा',
    chronologicalMilestones: 'डिस्चार्ज के बाद कालानुक्रमिक नैदानिक पड़ाव',
    viewFullTimeline: 'पूर्ण टाइमलाइन देखें',
    actionableFollowUpTasks: 'कार्रवाई योग्य फॉलो-अप कार्य',
    verifiedCitationsSub: 'प्रत्येक कार्य का सटीक नैदानिक साक्ष्यों के साथ सत्यापन किया गया है',
    filters: {
        all: 'सभी',
        pending: 'लंबित',
        completed: 'पूर्ण',
        needsReview: 'समीक्षा आवश्यक',
        appointment: 'नियुक्ति',
        test: 'परीक्षण'
    },
    sourceEvidence: 'स्रोत साक्ष्य',
    nearbyProvider: 'निकटतम प्रदाता',
    markDone: 'पूर्ण चिह्नित करें',
    followUpCalendar: 'फॉलो-अप कैलेंडर',
    tasksForDate: 'के लिए कार्य',
    todaysTasks: 'आज के कार्य',
    morning: 'सुबह',
    afternoon: 'दोपहर',
    evening: 'शाम',
    night: 'रात',
    clinicalSourceEvidence: 'नैदानिक स्रोत साक्ष्य',
    verifiedExtractionLineage: 'डिस्चार्ज सारांश से सत्यापित निष्कर्षण वंश',
    exactVerbatimCitation: 'सटीक शब्दशः उद्धरण',
    validatedBySafetyAgent: 'सुरक्षा एजेंट द्वारा सत्यापित।',
    providerMatching: 'निकटतम प्रदाता मिलान',
    informationalNotice: 'केवल सूचनात्मक प्रदाता मिलान — अपॉइंटमेंट बुकिंग नहीं।',
    close: 'बंद करें'
};
}),
"[project]/src/locales/ta.ts [app-ssr] (ecmascript)", ((__turbopack_context__) => {
"use strict";

__turbopack_context__.s([
    "ta",
    ()=>ta
]);
const ta = {
    brand: 'CareBridge',
    tagline: 'உங்கள் டிஸ்சார்ஜ். எங்கள் ஆதரவு.',
    dashboard: 'டாஷ்போர்டு',
    myCarePlan: 'என் பராமரிப்பு திட்டம்',
    timeline: 'காலவரிசை',
    tasks: 'பணிகள்',
    calendar: 'நாள்காட்டி',
    medications: 'மருந்துகள்',
    testsAndAppointments: 'பரிசோதனைகள் & சந்திப்புகள்',
    assistant: 'உதவியாளர்',
    comingSoon: 'விரைவில்',
    haveQuestion: 'கேள்வி உள்ளதா?',
    askCarePlanAssistant: 'பராமரிப்பு உதவியாளரிடம் கேளுங்கள்',
    patientDischargePortal: 'நோயாளி டிஸ்சார்ஜ் போர்ட்டல்',
    welcomeBack: 'மீண்டும் வருக',
    diagnosis: 'நோயறிதல்',
    dischargedOn: 'டிஸ்சார்ஜ் செய்யப்பட்ட நாள்',
    overallCarePlanProgress: 'ஒட்டுமொத்த பராமரிப்பு திட்ட முன்னேற்றம்',
    completed: 'நிறைவடைந்தது',
    pending: 'நிலுவையில் உள்ளது',
    underReview: 'ஆய்வில் உள்ளது',
    criticalWarningsTitle: 'முக்கிய எச்சரிக்கை அறிகுறிகள் — அவசர நடவடிக்கை',
    criticalWarningsSubtitle: 'டிஸ்சார்ஜ் சுருக்கத்தில் குறிப்பிட்டுள்ள பின்வரும் அறிகுறிகள் இருந்தால், உடனடியாக அவசர சிகிச்சையைப் பெறவும்:',
    emergencyLine: 'அவசர உதவி எண்: 108 / 112',
    followUpTimelineJourney: 'பின்தொடர் காலவரிசை பயணம்',
    chronologicalMilestones: 'டிஸ்சார்ஜிற்கு பிறகான காலவரிசை மைல்கற்கள்',
    viewFullTimeline: 'முழு காலவரிசையைப் பார்க்கவும்',
    actionableFollowUpTasks: 'செயல்படுத்த வேண்டிய பின்தொடர் பணிகள்',
    verifiedCitationsSub: 'ஒவ்வொரு பணியும் துல்லியமான மருத்துவ சான்றுகளுடன் சரிபார்க்கப்பட்டது',
    filters: {
        all: 'அனைத்தும்',
        pending: 'நிலுவையில்',
        completed: 'முடிந்தது',
        needsReview: 'ஆய்வு தேவை',
        appointment: 'சந்திப்பு',
        test: 'பரிசோதனை'
    },
    sourceEvidence: 'மூல சான்று',
    nearbyProvider: 'அருகிலுள்ள மருத்துவர்',
    markDone: 'முடிந்தது என குறி',
    followUpCalendar: 'பின்தொடர் நாள்காட்டி',
    tasksForDate: 'பணிகள் -',
    todaysTasks: 'இன்றைய பணிகள்',
    morning: 'காலை',
    afternoon: 'மதியம்',
    evening: 'மாலை',
    night: 'இரவு',
    clinicalSourceEvidence: 'மருத்துவ மூல சான்று',
    verifiedExtractionLineage: 'டிஸ்சார்ஜ் சுருக்கத்திலிருந்து சரிபார்க்கப்பட்ட தகவல்',
    exactVerbatimCitation: 'துல்லியமான மேற்கோள்',
    validatedBySafetyAgent: 'பாதுகாப்பு முகவரால் சரிபார்க்கப்பட்டது.',
    providerMatching: 'அருகிலுள்ள மருத்துவர் பொருத்தம்',
    informationalNotice: 'தகவல் மருத்துவர் பொருத்தம் மட்டுமே — முன்பதிவு அல்ல.',
    close: 'மூடு'
};
}),
]})(),
"[externals]/next/dist/compiled/next-server/app-page-turbo.runtime.dev.js [external] (next/dist/compiled/next-server/app-page-turbo.runtime.dev.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/compiled/next-server/app-page-turbo.runtime.dev.js", () => require("next/dist/compiled/next-server/app-page-turbo.runtime.dev.js"));

module.exports = mod;
}),
"[externals]/next/dist/server/app-render/action-async-storage.external.js [external] (next/dist/server/app-render/action-async-storage.external.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/action-async-storage.external.js", () => require("next/dist/server/app-render/action-async-storage.external.js"));

module.exports = mod;
}),
"[externals]/next/dist/server/app-render/after-task-async-storage.external.js [external] (next/dist/server/app-render/after-task-async-storage.external.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/after-task-async-storage.external.js", () => require("next/dist/server/app-render/after-task-async-storage.external.js"));

module.exports = mod;
}),
"[externals]/next/dist/server/app-render/dynamic-access-async-storage.external.js [external] (next/dist/server/app-render/dynamic-access-async-storage.external.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/dynamic-access-async-storage.external.js", () => require("next/dist/server/app-render/dynamic-access-async-storage.external.js"));

module.exports = mod;
}),
"[externals]/next/dist/server/app-render/work-async-storage.external.js [external] (next/dist/server/app-render/work-async-storage.external.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/work-async-storage.external.js", () => require("next/dist/server/app-render/work-async-storage.external.js"));

module.exports = mod;
}),
"[externals]/next/dist/server/app-render/work-unit-async-storage.external.js [external] (next/dist/server/app-render/work-unit-async-storage.external.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/app-render/work-unit-async-storage.external.js", () => require("next/dist/server/app-render/work-unit-async-storage.external.js"));

module.exports = mod;
}),
"[externals]/next/dist/server/runtime-reacts.external.js [external] (next/dist/server/runtime-reacts.external.js, cjs)", ((__turbopack_context__, module, exports) => {

var mod = __turbopack_context__.x("next/dist/server/runtime-reacts.external.js", () => require("next/dist/server/runtime-reacts.external.js"));

module.exports = mod;
}),
];

//# sourceMappingURL=%5Broot-of-the-server%5D__0v-m4do8jq056._.js.map