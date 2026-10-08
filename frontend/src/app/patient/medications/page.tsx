'use client';

import React from 'react';
import { Pill, ShieldAlert } from 'lucide-react';
import { usePatient } from '@/contexts/PatientContext';
import { useLanguage } from '@/locales/LanguageContext';

export default function MedicationsPage() {
  const { tasks, isLoading, error } = usePatient();
  const { t } = useLanguage();

  const medicationTasks = tasks.filter((task) => task.type === 'MEDICATION');

  if (isLoading) {
    return <div className="min-h-[60vh] flex items-center justify-center text-slate-500">Loading medications...</div>;
  }

  if (error) {
    return <div className="min-h-[60vh] flex items-center justify-center text-red-600">{error}</div>;
  }

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <Pill className="w-6 h-6 text-cyan-600" />
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">{t.medicationsTitle}</h1>
        </div>
      </div>

      <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-sm text-amber-900 shadow-sm">
        <p className="font-semibold">{t.medicationDisclaimer}</p>
      </div>

      {medicationTasks.length === 0 ? (
        <div className="bg-white border border-dashed border-slate-200 rounded-2xl p-12 text-center text-slate-500">
          {t.noMedicationsRecorded}
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          {medicationTasks.map((task) => {
            const explicitDosage = task.title.match(/\b\d+\s*(?:mg|mcg|g)\b/i)?.[0] || null;
            const explicitFrequency = task.frequency || null;
            const durationMatch = task.description.match(/for\s+[^,.]+/i)?.[0] || null;
            const instructions = task.description || task.sourceEvidence?.verbatimCitation || null;

            return (
              <div key={task.id} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
                <div className="flex items-center justify-between gap-3 mb-4">
                  <div>
                    <div className="text-xs font-bold uppercase tracking-[0.18em] text-orange-700">Medication</div>
                    <h2 className="mt-2 text-xl font-bold text-slate-900">{task.title}</h2>
                  </div>
                  <div className="rounded-full bg-orange-100 text-orange-700 px-2.5 py-1 text-[10px] font-bold uppercase">
                    {task.status}
                  </div>
                </div>

                <div className="space-y-3 text-sm text-slate-600">
                  {explicitDosage && <div><span className="font-semibold text-slate-800">Dosage:</span> {explicitDosage}</div>}
                  {explicitFrequency && <div><span className="font-semibold text-slate-800">Frequency:</span> {explicitFrequency}</div>}
                  {durationMatch && <div><span className="font-semibold text-slate-800">Duration:</span> {durationMatch}</div>}
                  {instructions && <div><span className="font-semibold text-slate-800">Instructions:</span> {instructions}</div>}
                  {!explicitDosage && !explicitFrequency && !durationMatch && !instructions && (
                    <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 p-3 text-slate-500">
                      {t.medicationClarification}
                    </div>
                  )}
                </div>

                {task.sourceEvidence && (
                  <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                    <span className="font-semibold text-slate-800">Source:</span> {task.sourceEvidence.sourceDocument}
                    <div className="mt-2 text-slate-500">“{task.sourceEvidence.verbatimCitation}”</div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <div className="bg-slate-100 border border-slate-200 rounded-2xl p-4 text-sm text-slate-600 flex items-start gap-3">
        <ShieldAlert className="w-5 h-5 text-slate-500 mt-0.5" />
        <div>
          <div className="font-semibold text-slate-800">Clarification</div>
          <div>{t.medicationClarification}</div>
        </div>
      </div>
    </div>
  );
}
