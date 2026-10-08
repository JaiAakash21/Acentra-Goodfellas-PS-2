'use client';

import React, { useState } from 'react';
import { ReviewItem, ModifiedTaskPayload } from '@/types/hospital';
import {
  User,
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  ShieldAlert,
  CheckCircle2,
  FileText,
  AlertTriangle,
  Award,
  Check,
  Edit3,
  X,
  History,
  Eye,
  Bot,
  Layers,
} from 'lucide-react';
import { ApproveModal, RejectModal, EditModal } from './ReviewModals';

interface ReviewDetailViewProps {
  review: ReviewItem;
  totalReviews: number;
  currentIndex: number;
  onNavigatePrev: () => void;
  onNavigateNext: () => void;
  onBackToQueue: () => void;
  onApprove: (reviewerNotes?: string) => Promise<void>;
  onEditAndApprove: (modifiedTask: ModifiedTaskPayload, reviewerNotes?: string) => Promise<void>;
  onReject: (rejectionReason: string, reviewerNotes?: string) => Promise<void>;
}

export const ReviewDetailView: React.FC<ReviewDetailViewProps> = ({
  review,
  totalReviews,
  currentIndex,
  onNavigatePrev,
  onNavigateNext,
  onBackToQueue,
  onApprove,
  onEditAndApprove,
  onReject,
}) => {
  const [reviewerNotes, setReviewerNotes] = useState(review.reviewerNotes || '');
  const [activeModal, setActiveModal] = useState<'APPROVE' | 'EDIT' | 'REJECT' | null>(null);

  const isResolved = review.status === 'APPROVED' || review.status === 'EDITED';
  const isRejected = review.status === 'REJECTED';

  const getPriorityBadge = (priority: ReviewItem['priority']) => {
    switch (priority) {
      case 'CRITICAL':
        return <span className="bg-rose-100 text-rose-800 border border-rose-200 text-[10px] font-black uppercase px-2.5 py-0.5 rounded">CRITICAL</span>;
      case 'HIGH':
        return <span className="bg-amber-100 text-amber-800 border border-amber-200 text-[10px] font-black uppercase px-2.5 py-0.5 rounded">HIGH</span>;
      case 'MEDIUM':
        return <span className="bg-cyan-100 text-cyan-800 border border-cyan-200 text-[10px] font-black uppercase px-2.5 py-0.5 rounded">MEDIUM</span>;
      default:
        return <span className="bg-slate-100 text-slate-700 border border-slate-200 text-[10px] font-black uppercase px-2.5 py-0.5 rounded">LOW</span>;
    }
  };

  return (
    <div className="space-y-6 select-none pb-12">
      {/* Top Patient Context & Prev/Next Navigation Bar */}
      <div className="bg-slate-900 text-white rounded-2xl p-4 shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4 border border-slate-800">
        <div className="flex items-center gap-3">
          <button
            onClick={onBackToQueue}
            className="p-2 rounded-xl bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700 transition-colors"
            title="Back to Review Queue"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/20 text-cyan-400 flex items-center justify-center font-bold text-sm shrink-0 border border-cyan-400/30">
              <User className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-extrabold text-sm text-white">{review.patientName}</span>
                <span className="text-xs font-mono text-cyan-300 bg-cyan-950 px-2 py-0.5 rounded border border-cyan-500/30">
                  {review.patientId}
                </span>
              </div>
              <div className="text-[11px] text-slate-400 font-mono mt-0.5">
                Discharged: <strong className="text-slate-200">{review.dischargeDate || '08 Oct 2026'}</strong> • Case: <strong className="text-slate-200">{review.caseType || 'Cardiology'}</strong>
              </div>
            </div>
          </div>
        </div>

        {/* Prev / Next Controls */}
        <div className="flex items-center gap-3 self-end sm:self-auto shrink-0">
          <span className="text-xs font-mono text-slate-400">
            {currentIndex + 1} of {totalReviews}
          </span>
          <div className="flex items-center gap-1 bg-slate-800 p-1 rounded-xl border border-slate-700">
            <button
              onClick={onNavigatePrev}
              disabled={currentIndex === 0}
              className="p-1.5 rounded-lg text-slate-300 hover:text-white hover:bg-slate-700 disabled:opacity-30 disabled:hover:bg-transparent"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={onNavigateNext}
              disabled={currentIndex === totalReviews - 1}
              className="p-1.5 rounded-lg text-slate-300 hover:text-white hover:bg-slate-700 disabled:opacity-30 disabled:hover:bg-transparent"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Safety Status Banner */}
      {isResolved ? (
        <div className="bg-emerald-950/90 text-emerald-200 rounded-2xl p-4 border border-emerald-500/50 shadow-sm flex items-center gap-3">
          <CheckCircle2 className="w-6 h-6 text-emerald-400 shrink-0" />
          <div>
            <div className="text-xs font-extrabold text-white uppercase tracking-wider">
              ✓ REVIEW RESOLVED
            </div>
            <p className="text-xs text-emerald-300/90 font-medium">
              This item is approved for inclusion in the patient follow-up plan.
            </p>
          </div>
        </div>
      ) : isRejected ? (
        <div className="bg-rose-950/90 text-rose-200 rounded-2xl p-4 border border-rose-500/50 shadow-sm flex items-center gap-3">
          <X className="w-6 h-6 text-rose-400 shrink-0" />
          <div>
            <div className="text-xs font-extrabold text-white uppercase tracking-wider">
              ✕ ITEM REJECTED
            </div>
            <p className="text-xs text-rose-300/90 font-medium">
              This instruction was rejected by the reviewer and will NOT appear on the patient dashboard.
            </p>
          </div>
        </div>
      ) : (
        <div className="bg-amber-500/10 text-amber-200 rounded-2xl p-4 border border-amber-500/40 shadow-sm flex items-center gap-3">
          <ShieldAlert className="w-6 h-6 text-amber-400 shrink-0" />
          <div>
            <div className="text-xs font-extrabold text-amber-400 uppercase tracking-wider">
              ⚠ HUMAN REVIEW REQUIRED
            </div>
            <p className="text-xs text-slate-300 font-medium">
              This item has not been published to the patient. Human validation is required before publication.
            </p>
          </div>
        </div>
      )}

      {/* Desktop Split-Screen Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* LEFT COLUMN: Source Evidence */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <FileText className="w-5 h-5 text-cyan-700" />
              <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
                Source Evidence
              </h3>
            </div>
            <span className="text-[10px] font-mono text-slate-400 bg-slate-100 px-2.5 py-1 rounded-md border border-slate-200">
              {review.sourceDocument}
            </span>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-center">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Document</div>
              <div className="text-xs font-bold text-slate-800 mt-1 truncate">
                {review.sourceDocument}
              </div>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-center">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Page</div>
              <div className="text-xs font-bold text-slate-800 mt-1">{review.sourcePage}</div>
            </div>
            <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-center">
              <div className="text-[10px] font-bold text-slate-400 uppercase">Section</div>
              <div className="text-xs font-bold text-slate-800 mt-1 truncate">
                {review.sourceSection}
              </div>
            </div>
          </div>

          {/* Synthetic Verbatim Citation Box */}
          <div className="space-y-2">
            <label className="text-xs font-extrabold text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
              <Award className="w-4 h-4 text-cyan-600" />
              <span>Exact Synthetic Source Text</span>
            </label>

            <div className="bg-amber-50/70 border border-amber-200/90 rounded-2xl p-4 text-xs font-serif text-slate-900 italic leading-relaxed shadow-inner">
              "{review.verbatimCitation}"
            </div>
          </div>

          {/* Source Metadata */}
          <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 space-y-2 text-xs">
            <div className="text-[10px] font-extrabold uppercase text-slate-400">
              Source Metadata
            </div>
            <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
              <div>Extraction Timestamp: <strong className="text-slate-800">{review.extractionTimestamp}</strong></div>
              <div>Field Name: <strong className="text-slate-800">{review.field}</strong></div>
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN: AI Interpretation & Reviewer Actions */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-cyan-700" />
              <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
                AI-Generated Interpretation
              </h3>
            </div>
            {getPriorityBadge(review.priority)}
          </div>

          {/* Task Type & Extracted Instruction */}
          <div className="space-y-2 bg-slate-50 p-4 rounded-2xl border border-slate-200">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-extrabold uppercase bg-cyan-100 text-cyan-800 px-2.5 py-0.5 rounded-full">
                Task Type: {review.taskType}
              </span>
              <span className="text-[10px] font-mono text-slate-400">Field: {review.field}</span>
            </div>

            <div className="font-mono text-xs font-bold text-slate-900 pt-1">
              "{review.extractedText}"
            </div>
          </div>

          {/* Extraction Confidence Progress Bar */}
          <div className="space-y-2 bg-slate-900 text-white p-4 rounded-2xl border border-slate-800">
            <div className="flex items-center justify-between text-xs">
              <span className="font-extrabold text-cyan-400">Extraction Confidence</span>
              <span className="font-mono font-bold text-white">{review.aiConfidence}%</span>
            </div>

            <div className="w-full bg-slate-800 rounded-full h-3 overflow-hidden border border-slate-700">
              <div
                className={`h-full transition-all duration-500 ${
                  review.aiConfidence < 60
                    ? 'bg-rose-500'
                    : review.aiConfidence < 70
                    ? 'bg-amber-400'
                    : 'bg-emerald-400'
                }`}
                style={{ width: `${review.aiConfidence}%` }}
              ></div>
            </div>

            <div className="flex items-center justify-between text-[10px] font-mono text-slate-400 pt-0.5">
              <span>Threshold: {review.confidenceThreshold}%</span>
              <span>
                Status:{' '}
                {review.aiConfidence < review.confidenceThreshold ? (
                  <strong className="text-amber-400">Below review threshold</strong>
                ) : (
                  <strong className="text-emerald-400">Meets threshold</strong>
                )}
              </span>
            </div>
          </div>

          {/* Reason for Review & Risk */}
          <div className="space-y-2 text-xs">
            <div className="font-extrabold text-slate-800">Reason for Review:</div>
            <p className="text-slate-600 bg-amber-50 p-3 rounded-xl border border-amber-200 font-medium">
              {review.reasonForReview}
            </p>

            <div className="font-extrabold text-slate-800 pt-1">Detected Risk:</div>
            <p className="text-slate-600 bg-rose-50 p-3 rounded-xl border border-rose-200 font-medium">
              {review.detectedRisk}
            </p>
          </div>

          {/* Evidence Lineage Visual Chain Diagram */}
          <div className="space-y-2 pt-2 border-t border-slate-100">
            <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-800 uppercase tracking-wider">
              <Layers className="w-4 h-4 text-cyan-600" />
              <span>Evidence Lineage</span>
            </div>

            <div className="bg-slate-900 text-slate-100 p-3.5 rounded-2xl font-mono text-[10px] flex items-center justify-between gap-1 overflow-x-auto border border-slate-800">
              <span className="bg-slate-800 px-2 py-1 rounded text-cyan-300">DISCHARGE SUMMARY</span>
              <span className="text-slate-500">→</span>
              <span className="bg-slate-800 px-2 py-1 rounded text-slate-300">SOURCE TEXT</span>
              <span className="text-slate-500">→</span>
              <span className="bg-slate-800 px-2 py-1 rounded text-amber-300">AI EXTRACTION</span>
              <span className="text-slate-500">→</span>
              <span className="bg-slate-800 px-2 py-1 rounded text-rose-300">SAFETY FLAG</span>
              <span className="text-slate-500">→</span>
              <span className="bg-cyan-900 text-cyan-200 px-2 py-1 rounded">HUMAN REVIEW</span>
              <span className="text-slate-500">→</span>
              <span className="bg-emerald-900 text-emerald-200 px-2 py-1 rounded">FINAL TASK</span>
            </div>
          </div>

          {/* Patient Impact Preview Card */}
          <div className="space-y-2.5 pt-2 border-t border-slate-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-800 uppercase tracking-wider">
                <Eye className="w-4 h-4 text-cyan-600" />
                <span>Patient Impact Preview</span>
              </div>
              <span className="text-[10px] font-extrabold uppercase bg-slate-100 text-slate-500 px-2 py-0.5 rounded">
                This is a preview only
              </span>
            </div>

            <div className="bg-slate-50 rounded-2xl p-4 border border-slate-200 space-y-3">
              <div className="text-xs font-bold">
                {isResolved ? (
                  <span className="text-emerald-700 flex items-center gap-1">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>✓ This action will appear in the patient's follow-up plan.</span>
                  </span>
                ) : (
                  <span className="text-amber-700 flex items-center gap-1">
                    <AlertTriangle className="w-4 h-4" />
                    <span>⚠ This action is NOT visible to the patient.</span>
                  </span>
                )}
              </div>

              {/* Patient Dashboard Card Mock Preview */}
              <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-2xs space-y-1 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-extrabold text-cyan-800 uppercase text-[10px]">
                    {review.taskType}
                  </span>
                  <span className="text-[10px] font-mono text-slate-400">10 Oct • 08:00 AM</span>
                </div>
                <div className="font-extrabold text-slate-900">
                  {review.modifiedTask?.title || review.field}
                </div>
                <p className="text-[11px] text-slate-600 line-clamp-2">
                  {review.modifiedTask?.description || review.extractedText}
                </p>
              </div>
            </div>
          </div>

          {/* Reviewer Notes */}
          <div className="space-y-2 pt-2 border-t border-slate-100">
            <label className="text-xs font-extrabold text-slate-800 uppercase tracking-wider">
              Reviewer Notes
            </label>
            <textarea
              value={reviewerNotes}
              onChange={(e) => setReviewerNotes(e.target.value)}
              placeholder="Source instruction was incomplete. Confirmed interpretation against the synthetic discharge documentation..."
              className="w-full h-20 p-3 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-cyan-500/40"
            />
          </div>

          {/* Reviewer Actions Toolbar */}
          {!isResolved && !isRejected && (
            <div className="pt-4 border-t border-slate-100 grid grid-cols-3 gap-3">
              <button
                onClick={() => setActiveModal('REJECT')}
                className="py-3 px-4 rounded-xl border border-rose-200 bg-rose-50 text-rose-700 font-extrabold text-xs hover:bg-rose-100 transition-colors text-center"
              >
                Reject
              </button>
              <button
                onClick={() => setActiveModal('EDIT')}
                className="py-3 px-4 rounded-xl border border-cyan-300 bg-cyan-50 text-cyan-800 font-extrabold text-xs hover:bg-cyan-100 transition-colors flex items-center justify-center gap-1"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit</span>
              </button>
              <button
                onClick={() => setActiveModal('APPROVE')}
                className="py-3 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs transition-colors shadow-xs flex items-center justify-center gap-1.5"
              >
                <Check className="w-4 h-4" />
                <span>Approve</span>
              </button>
            </div>
          )}

          {/* Audit History Log */}
          <div className="space-y-2 pt-4 border-t border-slate-100">
            <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-800 uppercase tracking-wider">
              <History className="w-4 h-4 text-cyan-600" />
              <span>Audit Timeline</span>
            </div>

            <div className="space-y-2 text-xs">
              {review.auditHistory.map((h) => (
                <div key={h.id} className="p-2.5 bg-slate-50 rounded-xl border border-slate-200/60 flex items-start gap-2">
                  <div className="w-2 h-2 rounded-full bg-cyan-500 mt-1.5 shrink-0"></div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900">{h.event}</span>
                      <span className="font-mono text-[10px] text-slate-400">{h.timestamp}</span>
                    </div>
                    <p className="text-[11px] text-slate-500 font-mono">{h.details}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Action Modals */}
      <ApproveModal
        isOpen={activeModal === 'APPROVE'}
        onClose={() => setActiveModal(null)}
        review={review}
        onConfirm={async () => {
          await onApprove(reviewerNotes);
          setActiveModal(null);
        }}
      />

      <EditModal
        isOpen={activeModal === 'EDIT'}
        onClose={() => setActiveModal(null)}
        review={review}
        onConfirm={async (modifiedPayload) => {
          await onEditAndApprove(modifiedPayload, reviewerNotes);
          setActiveModal(null);
        }}
      />

      <RejectModal
        isOpen={activeModal === 'REJECT'}
        onClose={() => setActiveModal(null)}
        review={review}
        onConfirm={async (reason) => {
          await onReject(reason, reviewerNotes);
          setActiveModal(null);
        }}
      />
    </div>
  );
};
