'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import { ArrowLeft, Bot, ShieldAlert, Sparkles } from 'lucide-react';
import { AssistantModal } from '@/components/patient/AssistantModal';
import { useLanguage } from '@/locales/LanguageContext';

export default function AssistantPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [isAssistantOpen, setIsAssistantOpen] = useState(true);

  const closeAssistant = () => {
    setIsAssistantOpen(false);
    router.push('/patient');
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-5xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-3">
            <Bot className="w-6 h-6 text-cyan-600" />
            <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">{t.assistantTitle}</h1>
          </div>
          <button
            type="button"
            onClick={() => router.push('/patient')}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 bg-slate-50 text-sm font-semibold text-slate-700 hover:bg-slate-100"
          >
            <ArrowLeft className="w-4 h-4" />
            Dashboard
          </button>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm">
        <div className="flex items-center gap-2 text-cyan-700 mb-3">
          <Sparkles className="w-5 h-5" />
          <h2 className="text-lg font-bold text-slate-900">CareBridge Assistant scope</h2>
        </div>
        <ul className="space-y-3 text-sm text-slate-600">
          <li>• Explains verified discharge instructions and care-plan organization.</li>
          <li>• Explains appointment information, testing schedules, and task status.</li>
          <li>• Points the patient to source evidence and verified instructions.</li>
          <li>• Answers non-clinical workflow questions using documented patient context.</li>
        </ul>
      </div>

      <div className="bg-amber-50 border border-amber-200 rounded-2xl p-5 text-sm text-amber-900 shadow-sm">
        <div className="flex items-center gap-2 font-bold mb-2">
          <ShieldAlert className="w-5 h-5" />
          Safety guardrails
        </div>
        <ul className="space-y-2">
          <li>• {t.assistantSafetyNotice}</li>
          <li>• {t.emergencyAdvice}</li>
          <li>• The assistant does not diagnose, prescribe, recommend treatment, or invent appointment details.</li>
        </ul>
      </div>

      <button
        type="button"
        onClick={() => setIsAssistantOpen(true)}
        className="inline-flex items-center justify-center rounded-2xl bg-cyan-600 px-5 py-3 text-sm font-bold text-white shadow-sm hover:bg-cyan-700"
      >
        Open CareBridge Assistant
      </button>

      <AssistantModal isOpen={isAssistantOpen} onClose={closeAssistant} />
    </div>
  );
}
