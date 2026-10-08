'use client';

import React, { useState } from 'react';
import { AlertTriangle, ShieldAlert, Check, X, Edit3, ShieldCheck } from 'lucide-react';
import { ReviewItem } from '@/types/hospital';

interface HumanReviewModalProps {
  isOpen: boolean;
  onClose: () => void;
  reviewItem: ReviewItem;
  onResolve: (action: 'APPROVE' | 'EDIT' | 'REJECT', editedText?: string) => void;
}

export const HumanReviewModal: React.FC<HumanReviewModalProps> = ({
  isOpen,
  onClose,
  reviewItem,
  onResolve,
}) => {
  const [editedText, setEditedText] = useState(reviewItem.extractedText);
  const [isEditing, setIsEditing] = useState(false);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4 select-none">
      <div className="bg-white rounded-3xl max-w-xl w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-200">
        {/* Modal Header */}
        <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-amber-100 text-amber-800 flex items-center justify-center shrink-0 border border-amber-300">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-black uppercase bg-amber-100 text-amber-900 px-2 py-0.5 rounded">
                  NEEDS HUMAN REVIEW
                </span>
                <span className="text-xs font-mono text-slate-400">
                  Confidence: <strong className="text-amber-700">{reviewItem.confidence}%</strong>
                </span>
              </div>
              <h3 className="font-extrabold text-base text-slate-900 tracking-tight mt-0.5">
                Clinical Safety & Ambiguity Verification
              </h3>
            </div>
          </div>

          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Safety Boundary Banner */}
        <div className="bg-blue-50 p-3.5 rounded-xl border border-blue-200 flex items-start gap-2.5 text-xs text-blue-950">
          <ShieldCheck className="w-4 h-4 text-blue-700 shrink-0 mt-0.5" />
          <p className="leading-relaxed">
            <strong>Clinical Safety Boundary:</strong> AI only extracts and organizes instructions. AI never diagnoses, changes medications, or makes independent clinical decisions.
          </p>
        </div>

        {/* Item Details */}
        <div className="space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-extrabold text-slate-700">Field:</span>
            <span className="font-mono text-slate-900 bg-slate-100 px-2.5 py-0.5 rounded border border-slate-200">
              {reviewItem.field}
            </span>
          </div>

          <div className="space-y-1">
            <span className="font-extrabold text-slate-700">Flagged Instruction Rationale:</span>
            <div className="p-3 bg-amber-50/60 rounded-xl border border-amber-200 text-amber-900 font-medium">
              {reviewItem.rationale}
            </div>
          </div>

          {/* Text Editing / Viewing */}
          <div className="space-y-1 pt-1">
            <div className="flex items-center justify-between">
              <span className="font-extrabold text-slate-700">Extracted Clinical Instruction:</span>
              <button
                onClick={() => setIsEditing(!isEditing)}
                className="text-cyan-700 font-bold hover:underline flex items-center gap-1 text-[11px]"
              >
                <Edit3 className="w-3 h-3" />
                <span>{isEditing ? 'Cancel Edit' : 'Edit Text'}</span>
              </button>
            </div>

            {isEditing ? (
              <textarea
                value={editedText}
                onChange={(e) => setEditedText(e.target.value)}
                className="w-full h-24 p-3 bg-white border border-cyan-400 rounded-xl font-mono text-xs focus:ring-2 focus:ring-cyan-400"
              />
            ) : (
              <div className="p-3 bg-slate-900 text-slate-100 rounded-xl font-mono text-xs border border-slate-800">
                {editedText}
              </div>
            )}
          </div>
        </div>

        {/* Action Buttons */}
        <div className="pt-2 border-t border-slate-100 flex items-center justify-end gap-3">
          <button
            onClick={() => onResolve('REJECT')}
            className="px-4 py-2.5 rounded-xl border border-rose-200 bg-rose-50 text-rose-700 font-extrabold text-xs hover:bg-rose-100 transition-colors"
          >
            Reject Instruction
          </button>

          {isEditing && (
            <button
              onClick={() => onResolve('EDIT', editedText)}
              className="px-4 py-2.5 rounded-xl border border-cyan-300 bg-cyan-50 text-cyan-800 font-extrabold text-xs hover:bg-cyan-100 transition-colors"
            >
              Save & Approve Edit
            </button>
          )}

          <button
            onClick={() => onResolve('APPROVE')}
            className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs transition-colors shadow-xs flex items-center gap-1.5"
          >
            <Check className="w-4 h-4" />
            <span>Approve As Verified</span>
          </button>
        </div>
      </div>
    </div>
  );
};
