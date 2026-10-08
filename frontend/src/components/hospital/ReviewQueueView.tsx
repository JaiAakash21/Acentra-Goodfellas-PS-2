'use client';

import React, { useState } from 'react';
import { ShieldCheck, AlertTriangle, CheckCircle2, Search } from 'lucide-react';
import { HospitalCase } from '@/types/hospital';

interface ReviewQueueViewProps {
  cases: HospitalCase[];
  onOpenReviewModal: (caseId: string, reviewId: string) => void;
}

export const ReviewQueueView: React.FC<ReviewQueueViewProps> = ({
  cases,
  onOpenReviewModal,
}) => {
  const [filter, setFilter] = useState<'ALL' | 'CRITICAL' | 'NEEDS_REVIEW' | 'RESOLVED'>('ALL');

  const allReviews = cases.flatMap((c) =>
    c.reviewItems.map((r) => ({ ...r, patientName: c.patientName, patientId: c.patientId }))
  );

  const filteredReviews = allReviews.filter((r) => {
    if (filter === 'ALL') return true;
    if (filter === 'NEEDS_REVIEW') return r.status === 'PENDING' || r.status === 'NEEDS_REVIEW';
    if (filter === 'RESOLVED') return r.status === 'APPROVED' || r.status === 'EDITED' || r.status === 'REJECTED';
    if (filter === 'CRITICAL') return (r.aiConfidence || r.confidence || 60) < 70;
    return true;
  });

  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5 select-none">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 pb-4">
        <div>
          <h3 className="font-extrabold text-lg text-slate-900 tracking-tight">
            Safety Review Queue
          </h3>
          <p className="text-xs text-slate-500">
            Escalated clinical instructions requiring human coordinator verification
          </p>
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-xl border border-slate-200">
          {(['ALL', 'CRITICAL', 'NEEDS_REVIEW', 'RESOLVED'] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 text-[11px] font-extrabold rounded-lg uppercase ${
                filter === f
                  ? 'bg-slate-900 text-white shadow-2xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {f.replace('_', ' ')}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 text-slate-400 font-extrabold uppercase text-[10px]">
              <th className="py-3 px-3">Patient</th>
              <th className="py-3 px-3">Field</th>
              <th className="py-3 px-3">Extracted Instruction</th>
              <th className="py-3 px-3">Confidence</th>
              <th className="py-3 px-3">Status</th>
              <th className="py-3 px-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
            {filteredReviews.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-8 text-center text-slate-400">
                  No review queue items match the filter.
                </td>
              </tr>
            ) : (
              filteredReviews.map((item) => (
                <tr key={item.id} className="hover:bg-slate-50">
                  <td className="py-3 px-3">
                    <div className="font-bold text-slate-900">{item.patientName}</div>
                    <div className="text-[10px] font-mono text-slate-400">{item.patientId}</div>
                  </td>
                  <td className="py-3 px-3 font-semibold text-slate-800">{item.field}</td>
                  <td className="py-3 px-3 max-w-xs truncate font-mono text-[11px]">
                    {item.extractedText}
                  </td>
                  <td className="py-3 px-3 font-mono font-bold text-amber-700">
                    {item.aiConfidence || item.confidence}%
                  </td>
                  <td className="py-3 px-3">
                    <span
                      className={`text-[9px] font-extrabold uppercase px-2 py-0.5 rounded ${
                        item.status === 'PENDING' || item.status === 'NEEDS_REVIEW'
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-emerald-100 text-emerald-800'
                      }`}
                    >
                      {item.status}
                    </span>
                  </td>
                  <td className="py-3 px-3 text-right">
                    <button
                      onClick={() => onOpenReviewModal(item.caseId, item.id)}
                      className="text-[11px] font-extrabold text-cyan-700 hover:text-cyan-800 bg-cyan-50 hover:bg-cyan-100 border border-cyan-200 px-3 py-1 rounded-lg"
                    >
                      Review
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
