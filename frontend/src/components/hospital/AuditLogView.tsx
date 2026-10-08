'use client';

import React from 'react';
import { AuditEvent } from '@/types/hospital';
import { Activity, ShieldCheck, CheckCircle2, Bot } from 'lucide-react';

interface AuditLogViewProps {
  events: AuditEvent[];
}

export const AuditLogView: React.FC<AuditLogViewProps> = ({ events }) => {
  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5 select-none">
      <div className="flex items-center justify-between border-b border-slate-100 pb-4">
        <div>
          <h3 className="font-extrabold text-lg text-slate-900 tracking-tight">
            Activity & Audit Log
          </h3>
          <p className="text-xs text-slate-500">
            Immutable audit trail of agent pipeline executions, reviews, and plan publications
          </p>
        </div>
      </div>

      <div className="space-y-3">
        {events.map((evt) => (
          <div
            key={evt.id}
            className="p-3.5 rounded-xl border border-slate-100 bg-slate-50/70 flex items-start gap-3 text-xs"
          >
            <div className="w-8 h-8 rounded-lg bg-cyan-100 text-cyan-700 flex items-center justify-center shrink-0 border border-cyan-200 mt-0.5">
              {evt.type === 'PUBLISH' ? (
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
              ) : evt.type === 'REVIEW' ? (
                <ShieldCheck className="w-4 h-4 text-amber-600" />
              ) : (
                <Bot className="w-4 h-4 text-cyan-600" />
              )}
            </div>

            <div className="space-y-0.5 flex-1 min-w-0">
              <div className="flex items-center justify-between">
                <span className="font-extrabold text-slate-900">{evt.action}</span>
                <span className="font-mono text-[10px] text-slate-400">{evt.timestamp}</span>
              </div>
              <div className="text-[11px] text-slate-600">
                Patient: <strong className="text-slate-800">{evt.patientName}</strong> • Performed by: <span className="font-semibold text-slate-700">{evt.performedBy}</span>
              </div>
              <p className="text-[11px] text-slate-500 font-mono pt-0.5">
                {evt.details}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
