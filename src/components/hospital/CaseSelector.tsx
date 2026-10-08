'use client';

import React from 'react';
import { User, FileText, ChevronRight } from 'lucide-react';
import { HospitalCase } from '@/types/hospital';

interface CaseSelectorProps {
  cases: HospitalCase[];
  selectedCaseId: string;
  onSelectCase: (caseId: string) => void;
}

export const CaseSelector: React.FC<CaseSelectorProps> = ({
  cases,
  selectedCaseId,
  onSelectCase,
}) => {
  return (
    <div className="bg-white rounded-2xl p-4 shadow-sm border border-slate-200 space-y-3 select-none">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-cyan-700" />
          <h3 className="font-extrabold text-xs text-slate-900 tracking-tight">
            Demo Cases & Synthetic Discharge Summaries:
          </h3>
        </div>
        <span className="text-[10px] text-slate-400 font-mono">
          Select a case to load clinical record
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {cases.map((c) => {
          const isSelected = c.id === selectedCaseId;
          return (
            <button
              key={c.id}
              onClick={() => onSelectCase(c.id)}
              className={`p-3.5 rounded-xl text-left border transition-all flex items-center justify-between gap-3 ${
                isSelected
                  ? 'bg-slate-900 text-white border-slate-900 shadow-md ring-2 ring-cyan-500/50'
                  : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100 hover:border-slate-300'
              }`}
            >
              <div className="space-y-1 min-w-0">
                <div className="flex items-center gap-1.5">
                  <User className={`w-3.5 h-3.5 shrink-0 ${isSelected ? 'text-cyan-400' : 'text-slate-400'}`} />
                  <span className="font-extrabold text-xs truncate">{c.patientName}</span>
                </div>
                <div className={`text-[10px] font-mono truncate ${isSelected ? 'text-slate-300' : 'text-slate-500'}`}>
                  {c.patientId} • {c.caseType}
                </div>
              </div>

              <ChevronRight className={`w-4 h-4 shrink-0 ${isSelected ? 'text-cyan-400' : 'text-slate-300'}`} />
            </button>
          );
        })}
      </div>
    </div>
  );
};
