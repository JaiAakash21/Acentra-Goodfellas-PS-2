'use client';

import React from 'react';
import { Calendar, Activity, Pill, AlertTriangle, FileText, CheckCircle2, Search, ShieldCheck } from 'lucide-react';
import { CareTask } from '@/types/task';
import { HospitalCase } from '@/types/hospital';

interface GeneratedPlanSectionProps {
  selectedCase: HospitalCase;
  tasks: CareTask[];
  onInspectEvidence: (taskId: string) => void;
  onOpenReviewModal: () => void;
}

export const GeneratedPlanSection: React.FC<GeneratedPlanSectionProps> = ({
  selectedCase,
  tasks,
  onInspectEvidence,
  onOpenReviewModal,
}) => {
  const getTaskIcon = (type: CareTask['type']) => {
    switch (type) {
      case 'APPOINTMENT': return <Calendar className="w-4 h-4 text-cyan-600" />;
      case 'TEST': return <Activity className="w-4 h-4 text-purple-600" />;
      case 'MEDICATION': return <Pill className="w-4 h-4 text-amber-600" />;
      case 'WOUND_CARE': return <AlertTriangle className="w-4 h-4 text-orange-600" />;
      default: return <FileText className="w-4 h-4 text-slate-600" />;
    }
  };

  const pendingReviewItems = selectedCase.reviewItems.filter((r) => r.status === 'PENDING');

  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5 select-none">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-extrabold uppercase bg-cyan-100 text-cyan-800 px-2.5 py-0.5 rounded-full">
              PATIENT FOLLOW-UP PLAN
            </span>
            <span className="text-xs font-bold text-slate-900">
              {selectedCase.patientName} ({selectedCase.patientId})
            </span>
          </div>

          <h3 className="font-extrabold text-base text-slate-900 tracking-tight mt-1">
            Generated Action Items & Evidence Lineage
          </h3>
        </div>

        <div className="flex items-center gap-3 text-xs font-mono">
          <span className="text-slate-400">
            Status: <strong className="text-emerald-700">{selectedCase.status}</strong>
          </span>
          <span className="text-slate-300">|</span>
          <span className="text-slate-400">
            Updated: <strong className="text-slate-700">16:25:28</strong>
          </span>
        </div>
      </div>

      {/* Human Review Banner if items flagged */}
      {pendingReviewItems.length > 0 && (
        <div className="bg-amber-50 rounded-2xl p-4 border border-amber-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-amber-100 text-amber-800 flex items-center justify-center shrink-0 border border-amber-300">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs font-extrabold text-amber-900">
                ⚠ {pendingReviewItems.length} Clinical Item Requires Human Coordinator Review
              </div>
              <p className="text-[11px] text-amber-700">
                Extracted instruction confidence is below threshold or clinically sensitive.
              </p>
            </div>
          </div>

          <button
            onClick={onOpenReviewModal}
            className="bg-amber-600 hover:bg-amber-700 text-white font-extrabold text-xs px-4 py-2 rounded-xl transition-all shadow-xs"
          >
            Review & Resolve Flag
          </button>
        </div>
      )}

      {/* Actionable Task Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {tasks.map((task) => (
          <div
            key={task.id}
            className="bg-slate-50/70 p-4 rounded-2xl border border-slate-200/90 flex flex-col justify-between space-y-3 hover:border-cyan-300 transition-all"
          >
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 rounded-lg bg-white flex items-center justify-center shrink-0 border border-slate-200">
                    {getTaskIcon(task.type)}
                  </div>
                  <span className="text-[10px] font-extrabold uppercase text-slate-500">
                    {task.type.replace('_', ' ')}
                  </span>
                </div>

                <span className="text-[9px] font-black uppercase bg-rose-100 text-rose-800 px-2 py-0.5 rounded">
                  Priority: HIGH
                </span>
              </div>

              <h4 className="text-xs font-extrabold text-slate-900 leading-snug">
                {task.title}
              </h4>
              <p className="text-[11px] text-slate-500 line-clamp-2">
                {task.description}
              </p>
            </div>

            <div className="pt-2 border-t border-slate-200/60 flex items-center justify-between gap-2 text-xs">
              <span className="text-[11px] font-semibold text-slate-500">
                Due: <strong className="text-slate-800">{task.date}</strong>
              </span>

              <button
                onClick={() => onInspectEvidence(task.id)}
                className="text-[11px] font-extrabold text-cyan-700 hover:text-cyan-800 bg-white hover:bg-cyan-50 border border-cyan-200 px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1 shadow-2xs"
              >
                <Search className="w-3 h-3 text-cyan-600" />
                <span>Inspect Evidence</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
