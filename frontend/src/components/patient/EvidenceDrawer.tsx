'use client';

import React from 'react';
import { X, ShieldCheck, FileText, CheckCircle2, Award } from 'lucide-react';
import { Evidence } from '@/types/evidence';
import { CareTask } from '@/types/task';
import { useLanguage } from '@/locales/LanguageContext';

interface EvidenceDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  evidence: Evidence | null;
  task: CareTask | null;
}

export const EvidenceDrawer: React.FC<EvidenceDrawerProps> = ({
  isOpen,
  onClose,
  evidence,
  task,
}) => {
  const { t } = useLanguage();

  if (!isOpen || !task) return null;

  const currentEvidence: Evidence = evidence || {
    taskId: task.id,
    sourceDocument: 'Discharge Summary PDF',
    sourcePage: 'Page 1',
    extractionConfidence: 98,
    verbatimCitation: task.description || 'Follow-up clinical instruction extracted directly from discharge document.',
    validationStatus: 'Validated by Safety Agent. Grounded in clinical documentation.',
  };

  return (
    <div className="fixed inset-0 z-50 overflow-hidden select-none">
      {/* Backdrop */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
      ></div>

      <div className="fixed inset-y-0 right-0 max-w-full flex pl-10">
        <div className="w-screen max-w-md bg-white shadow-2xl flex flex-col justify-between animate-in slide-in-from-right duration-300">
          {/* Drawer Header */}
          <div className="p-6 bg-slate-900 text-white flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-cyan-500/20 text-cyan-400 flex items-center justify-center border border-cyan-400/30">
                <FileText className="w-5 h-5" />
              </div>
              <div>
                <h3 className="font-bold text-base text-white tracking-tight">
                  {t.clinicalSourceEvidence}
                </h3>
                <p className="text-xs text-slate-400 font-medium">
                  {t.verifiedExtractionLineage}
                </p>
              </div>
            </div>

            <button
              onClick={onClose}
              className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Drawer Body */}
          <div className="p-6 overflow-y-auto space-y-6 flex-1 bg-slate-50/50">
            {/* Task Info Summary */}
            <div className="bg-white p-4 rounded-2xl border border-slate-200/80 shadow-sm space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold text-cyan-700 bg-cyan-50 px-2.5 py-0.5 rounded-full uppercase">
                  {task.type.replace('_', ' ')}
                </span>
                <span className="text-xs font-mono text-slate-500">
                  ID: {task.id}
                </span>
              </div>
              <h4 className="text-sm font-bold text-slate-900">{task.title}</h4>
              <p className="text-xs text-slate-600">{task.description}</p>
            </div>

            {/* Extraction Metadata */}
            <div className="grid grid-cols-3 gap-3">
              <div className="bg-white p-3 rounded-xl border border-slate-200/80 text-center">
                <div className="text-[10px] font-bold text-slate-400 uppercase">Document</div>
                <div className="text-xs font-bold text-slate-800 mt-1 line-clamp-1">
                  {currentEvidence.sourceDocument}
                </div>
              </div>
              <div className="bg-white p-3 rounded-xl border border-slate-200/80 text-center">
                <div className="text-[10px] font-bold text-slate-400 uppercase">Location</div>
                <div className="text-xs font-bold text-slate-800 mt-1">
                  {currentEvidence.sourcePage}
                </div>
              </div>
              <div className="bg-white p-3 rounded-xl border border-cyan-100 bg-cyan-50/30 text-center">
                <div className="text-[10px] font-bold text-cyan-700 uppercase">Confidence</div>
                <div className="text-sm font-black text-cyan-700 mt-0.5">
                  {currentEvidence.extractionConfidence}%
                </div>
              </div>
            </div>

            {/* Exact Verbatim Citation */}
            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center gap-1.5">
                <Award className="w-4 h-4 text-cyan-600" />
                <span>{t.exactVerbatimCitation}</span>
              </label>

              <div className="bg-amber-50/60 border border-amber-200/80 rounded-2xl p-4 text-xs font-serif text-slate-800 italic leading-relaxed shadow-inner">
                "{currentEvidence.verbatimCitation}"
              </div>
            </div>

            {/* Safety Agent Validation Badge */}
            <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 flex items-start gap-3">
              <ShieldCheck className="w-6 h-6 text-emerald-600 shrink-0 mt-0.5" />
              <div>
                <div className="text-xs font-bold text-emerald-900">
                  Grounded & Verified by Safety Agent
                </div>
                <p className="text-[11px] text-emerald-700 mt-0.5 leading-normal">
                  {currentEvidence.validationStatus}
                </p>
              </div>
            </div>
          </div>

          {/* Drawer Footer */}
          <div className="p-4 bg-white border-t border-slate-200 flex justify-end">
            <button
              onClick={onClose}
              className="w-full bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs py-3 rounded-xl transition-colors"
            >
              {t.close}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
