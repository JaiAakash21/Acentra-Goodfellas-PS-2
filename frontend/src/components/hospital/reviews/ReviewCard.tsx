'use client';

import React from 'react';
import { ReviewItem } from '@/types/hospital';
import { User, FileText, ArrowRight, AlertTriangle, CheckCircle2, XCircle, Clock } from 'lucide-react';

interface ReviewCardProps {
  review: ReviewItem;
  onOpenReview: (reviewId: string) => void;
}

export const ReviewCard: React.FC<ReviewCardProps> = ({ review, onOpenReview }) => {
  const getPriorityBadge = (priority: ReviewItem['priority']) => {
    switch (priority) {
      case 'CRITICAL':
        return <span className="bg-rose-100 text-rose-800 border border-rose-200 text-[10px] font-black uppercase px-2 py-0.5 rounded">CRITICAL</span>;
      case 'HIGH':
        return <span className="bg-amber-100 text-amber-800 border border-amber-200 text-[10px] font-black uppercase px-2 py-0.5 rounded">HIGH</span>;
      case 'MEDIUM':
        return <span className="bg-cyan-100 text-cyan-800 border border-cyan-200 text-[10px] font-black uppercase px-2 py-0.5 rounded">MEDIUM</span>;
      default:
        return <span className="bg-slate-100 text-slate-700 border border-slate-200 text-[10px] font-black uppercase px-2 py-0.5 rounded">LOW</span>;
    }
  };

  const getStatusBadge = (status: ReviewItem['status']) => {
    switch (status) {
      case 'APPROVED':
      case 'EDITED':
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-emerald-800 bg-emerald-100 border border-emerald-200 px-2.5 py-0.5 rounded-full">
            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
            <span>{status === 'EDITED' ? 'EDITED & APPROVED' : 'APPROVED'}</span>
          </span>
        );
      case 'REJECTED':
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-rose-800 bg-rose-100 border border-rose-200 px-2.5 py-0.5 rounded-full">
            <XCircle className="w-3 h-3 text-rose-600" />
            <span>REJECTED</span>
          </span>
        );
      default:
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-amber-800 bg-amber-100 border border-amber-200 px-2.5 py-0.5 rounded-full">
            <AlertTriangle className="w-3 h-3 text-amber-600" />
            <span>NEEDS REVIEW</span>
          </span>
        );
    }
  };

  return (
    <div className="bg-white rounded-2xl p-5 shadow-sm border border-slate-200 hover:border-cyan-400 transition-all space-y-4 select-none flex flex-col justify-between">
      <div className="space-y-3">
        {/* Top Bar */}
        <div className="flex items-center justify-between gap-2">
          {getStatusBadge(review.status)}
          <div className="flex items-center gap-2">
            {getPriorityBadge(review.priority)}
            <span className="text-[10px] font-mono font-bold bg-slate-900 text-cyan-300 px-2 py-0.5 rounded">
              AI: {review.aiConfidence}%
            </span>
          </div>
        </div>

        {/* Patient Context */}
        <div className="flex items-center gap-2.5 bg-slate-50 p-2.5 rounded-xl border border-slate-100">
          <div className="w-8 h-8 rounded-lg bg-white flex items-center justify-center shrink-0 border border-slate-200">
            <User className="w-4 h-4 text-cyan-700" />
          </div>
          <div>
            <div className="font-extrabold text-xs text-slate-900">{review.patientName}</div>
            <div className="text-[10px] font-mono text-slate-500">
              {review.patientId} • {review.caseType}
            </div>
          </div>
        </div>

        {/* Issue & Task Info */}
        <div className="space-y-1">
          <div className="text-[10px] font-extrabold uppercase text-slate-400 tracking-wider">
            Issue: <span className="text-slate-700 font-bold">{review.issueSummary}</span>
          </div>
          <h4 className="font-extrabold text-xs text-slate-900 leading-snug">
            {review.field}
          </h4>
          <p className="text-[11px] font-mono text-slate-600 bg-slate-100 p-2 rounded-lg line-clamp-2 border border-slate-200/60">
            "{review.extractedText}"
          </p>
        </div>
      </div>

      {/* Card Footer */}
      <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2 text-xs">
        <div className="flex items-center gap-1.5 text-[10px] text-slate-400 font-mono">
          <FileText className="w-3.5 h-3.5 text-slate-400" />
          <span>{review.sourcePage}</span>
        </div>

        <button
          onClick={() => onOpenReview(review.id)}
          className="bg-slate-900 hover:bg-slate-800 text-white font-extrabold text-xs px-3.5 py-1.5 rounded-xl transition-colors flex items-center gap-1.5 shadow-2xs"
        >
          <span>Open Review</span>
          <ArrowRight className="w-3.5 h-3.5 text-cyan-400" />
        </button>
      </div>
    </div>
  );
};
