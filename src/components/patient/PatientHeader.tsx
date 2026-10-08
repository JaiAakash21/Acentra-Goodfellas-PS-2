'use client';

import React from 'react';
import { MessageSquare } from 'lucide-react';
import { Patient } from '@/types/patient';

interface PatientHeaderProps {
  patient: Patient;
  onOpenAssistant: () => void;
}

export const PatientHeader: React.FC<PatientHeaderProps> = ({
  patient,
  onOpenAssistant,
}) => {
  return (
    <div className="bg-[#0b1e32] text-white rounded-2xl p-6 sm:p-7 shadow-lg relative overflow-hidden select-none border border-slate-800">
      {/* Background Decorative Cross Pattern */}
      <div className="absolute right-6 top-1/2 -translate-y-1/2 opacity-10 pointer-events-none hidden sm:block">
        <svg width="180" height="180" viewBox="0 0 100 100" fill="currentColor">
          <path d="M35 0h30v35h35v30H65v35H35V65H0V35h35Z" />
        </svg>
      </div>

      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 relative z-10">
        {/* Info Left */}
        <div className="space-y-2">
          <div className="flex items-center gap-3 text-xs">
            <span className="bg-[#123652] text-cyan-300 font-extrabold text-[11px] px-3 py-1 rounded-full border border-cyan-500/30">
              Patient Discharge Portal
            </span>
            <span className="text-slate-400 font-mono text-[11px]">
              ID: <strong className="text-slate-200">{patient.patientPortalId}</strong>
            </span>
          </div>

          <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white pt-1">
            {patient.name ? `Welcome back, ${patient.name} 👋` : 'Welcome back 👋'}
          </h2>

          <div className="text-xs text-slate-300 font-medium pt-0.5">
            <strong>Diagnosis:</strong> {patient.diagnosis || 'Acute Coronary Syndrome s/p Drug-Eluting Stent Placement'}
          </div>

          <div className="text-xs text-slate-400">
            Discharged on <span>{patient.dischargeDate || '2026-10-08'}</span> • <span>{patient.hospital || 'Metro Apex Hospital, Chennai'}</span>
          </div>
        </div>

        {/* Assistant Right Button */}
        <div className="shrink-0">
          <button
            onClick={onOpenAssistant}
            className="w-full md:w-auto bg-[#00d2eb] hover:bg-[#00be00] text-slate-950 font-extrabold text-xs px-5 py-3 rounded-2xl transition-all flex items-center justify-center gap-2 shadow-lg shadow-cyan-500/20 active:scale-95 border border-cyan-300/40"
          >
            <MessageSquare className="w-4 h-4 fill-slate-950 text-slate-950" />
            <span>Ask CarePlan Assistant</span>
          </button>
        </div>
      </div>
    </div>
  );
};
