'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import { MessageSquare, Sparkles, Building2 } from 'lucide-react';
import { Patient } from '@/types/patient';
import { useLanguage } from '@/locales/LanguageContext';

interface PatientHeaderProps {
  patient: Patient;
  onOpenAssistant: () => void;
}

export const PatientHeader: React.FC<PatientHeaderProps> = ({ patient, onOpenAssistant }) => {
  const { t } = useLanguage();
  const router = useRouter();

  const handleAssistantClick = () => {
    router.push('/patient/assistant');
    onOpenAssistant();
  };

  return (
    <div className="w-full bg-gradient-to-r from-[#0a1829] via-[#0e253d] to-[#123150] text-white rounded-3xl p-6 sm:p-8 shadow-xl relative overflow-hidden border border-slate-800">
      {/* Background medical icon graphic watermark */}
      <div className="absolute right-12 bottom-[-20px] opacity-5 pointer-events-none select-none">
        <Building2 className="w-80 h-80 text-white" />
      </div>

      <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="space-y-3 max-w-3xl">
          {/* Top Badges */}
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 text-xs font-semibold px-3 py-1 rounded-full backdrop-blur-sm">
              {t.patientDischargePortal}
            </span>
            <span className="bg-slate-800/80 text-slate-300 text-xs font-mono px-3 py-1 rounded-full border border-slate-700">
              ID: {patient.patientPortalId}
            </span>
          </div>

          {/* Greeting Title */}
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight flex items-center gap-2">
            {t.welcomeBack}, {patient.name} <span className="inline-block animate-bounce">👋</span>
          </h1>

          {/* Clinical Info & Hospital */}
          <div className="space-y-1">
            <p className="text-sm text-cyan-100 font-medium">
              <span className="text-slate-400">{t.diagnosis}:</span> {patient.diagnosis}
            </p>
            <p className="text-xs text-slate-300 flex items-center gap-2">
              <span>{t.dischargedOn} {patient.dischargeDate}</span>
              <span>•</span>
              <span className="text-cyan-200">{patient.hospital}</span>
            </p>
          </div>
        </div>

        {/* Right CTA Button */}
        <div className="shrink-0">
          <button
            onClick={handleAssistantClick}
            className="w-full sm:w-auto bg-[#00d8f6] hover:bg-[#00c2de] text-slate-950 font-bold px-6 py-3.5 rounded-2xl shadow-lg shadow-cyan-500/25 flex items-center justify-center gap-2.5 transition-all duration-200 hover:scale-[1.02] active:scale-[0.98]"
          >
            <MessageSquare className="w-5 h-5 fill-slate-950 stroke-none" />
            <span>{t.askCarePlanAssistant}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
