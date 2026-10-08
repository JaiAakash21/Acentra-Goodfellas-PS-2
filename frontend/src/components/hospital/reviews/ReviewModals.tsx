'use client';

import React, { useState } from 'react';
import { X, Check, Edit3, AlertTriangle, ShieldCheck, Bot, UserCheck } from 'lucide-react';
import { ReviewItem, ModifiedTaskPayload, TaskCategory, ReviewPriority } from '@/types/hospital';

// ----------------------------------------------------
// 1. APPROVE CONFIRMATION MODAL
// ----------------------------------------------------
interface ApproveModalProps {
  isOpen: boolean;
  onClose: () => void;
  review: ReviewItem;
  onConfirm: () => Promise<void>;
}

export const ApproveModal: React.FC<ApproveModalProps> = ({
  isOpen,
  onClose,
  review,
  onConfirm,
}) => {
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4 select-none">
      <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-200">
        <div className="flex items-start justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-emerald-100 text-emerald-800 flex items-center justify-center shrink-0 border border-emerald-300">
              <Check className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
                Approve Follow-up Action?
              </h3>
              <p className="text-xs text-slate-500 font-medium">
                This action will become part of the patient's approved follow-up plan.
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Confirmation Details */}
        <div className="space-y-3 bg-slate-50 p-4 rounded-2xl border border-slate-200 text-xs">
          <div className="flex justify-between">
            <span className="font-bold text-slate-500">Patient:</span>
            <span className="font-extrabold text-slate-900">{review.patientName} ({review.patientId})</span>
          </div>
          <div className="flex justify-between">
            <span className="font-bold text-slate-500">Task Field:</span>
            <span className="font-extrabold text-slate-900">{review.field}</span>
          </div>
          <div className="flex justify-between">
            <span className="font-bold text-slate-500">Priority:</span>
            <span className="font-extrabold text-amber-700">{review.priority}</span>
          </div>
          <div className="space-y-1 pt-1 border-t border-slate-200">
            <span className="font-bold text-slate-500">Source Evidence Snippet:</span>
            <div className="italic text-slate-800 bg-white p-2.5 rounded-xl border border-slate-200 font-serif">
              "{review.verbatimCitation}"
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="pt-2 flex items-center justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2.5 rounded-xl border border-slate-200 text-slate-700 font-extrabold text-xs hover:bg-slate-100"
          >
            Cancel
          </button>
          <button
            onClick={async () => {
              setIsSubmitting(true);
              await onConfirm();
              setIsSubmitting(false);
            }}
            disabled={isSubmitting}
            className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-extrabold text-xs transition-colors shadow-xs flex items-center gap-1.5"
          >
            <Check className="w-4 h-4" />
            <span>{isSubmitting ? 'Publishing...' : 'Approve & Publish'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

// ----------------------------------------------------
// 2. EDIT FORM MODAL (AI vs Reviewer Modified)
// ----------------------------------------------------
interface EditModalProps {
  isOpen: boolean;
  onClose: () => void;
  review: ReviewItem;
  onConfirm: (modifiedPayload: ModifiedTaskPayload) => Promise<void>;
}

export const EditModal: React.FC<EditModalProps> = ({
  isOpen,
  onClose,
  review,
  onConfirm,
}) => {
  const [taskType, setTaskType] = useState<TaskCategory>(review.taskType || 'MEDICATION');
  const [title, setTitle] = useState(review.field);
  const [description, setDescription] = useState(review.extractedText);
  const [date, setDate] = useState('10 Oct 2026');
  const [time, setTime] = useState('08:00 AM');
  const [frequency, setFrequency] = useState('Daily Morning');
  const [priority, setPriority] = useState<ReviewPriority>(review.priority);
  const [notes, setNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    await onConfirm({
      title,
      description,
      date,
      time,
      frequency,
      priority,
      taskType,
      notes,
    });
    setIsSubmitting(false);
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4 select-none">
      <div className="bg-white rounded-3xl max-w-2xl w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-200 max-h-[90vh] overflow-y-auto">
        <div className="flex items-start justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-cyan-100 text-cyan-800 flex items-center justify-center shrink-0 border border-cyan-300">
              <Edit3 className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
                Edit Follow-up Instruction
              </h3>
              <p className="text-xs text-slate-500 font-medium">
                Modify extracted instruction before approving for patient follow-up plan.
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Visual Comparison: AI Extracted vs Reviewer Modified */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="bg-slate-900 text-slate-100 p-3.5 rounded-2xl border border-slate-800 space-y-1">
            <div className="flex items-center gap-1.5 text-[10px] font-extrabold uppercase text-cyan-400">
              <Bot className="w-3.5 h-3.5" />
              <span>AI Extracted</span>
            </div>
            <div className="font-mono text-[11px] text-slate-300">
              "{review.extractedText}"
            </div>
          </div>

          <div className="bg-cyan-50 text-cyan-950 p-3.5 rounded-2xl border border-cyan-200 space-y-1">
            <div className="flex items-center gap-1.5 text-[10px] font-extrabold uppercase text-cyan-800">
              <UserCheck className="w-3.5 h-3.5" />
              <span>Reviewer Modified</span>
            </div>
            <div className="font-mono text-[11px] text-cyan-900 font-bold">
              "{description}"
            </div>
          </div>
        </div>

        {/* Form Fields */}
        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="font-extrabold text-slate-700">Task Type</label>
              <select
                value={taskType}
                onChange={(e) => setTaskType(e.target.value as TaskCategory)}
                className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
              >
                <option value="MEDICATION">MEDICATION</option>
                <option value="APPOINTMENT">APPOINTMENT</option>
                <option value="TEST">TEST</option>
                <option value="WARNING">WARNING</option>
                <option value="WOUND_CARE">WOUND CARE</option>
                <option value="DIET">DIET</option>
                <option value="REHABILITATION">REHABILITATION</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="font-extrabold text-slate-700">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as ReviewPriority)}
                className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
              >
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
            </div>
          </div>

          <div className="space-y-1">
            <label className="font-extrabold text-slate-700">Task Title</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
            />
          </div>

          <div className="space-y-1">
            <label className="font-extrabold text-slate-700">Refined Instruction Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="space-y-1">
              <label className="font-extrabold text-slate-700">Date</label>
              <input
                type="text"
                value={date}
                onChange={(e) => setDate(e.target.value)}
                className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
              />
            </div>
            <div className="space-y-1">
              <label className="font-extrabold text-slate-700">Time</label>
              <input
                type="text"
                value={time}
                onChange={(e) => setTime(e.target.value)}
                className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
              />
            </div>
            <div className="space-y-1">
              <label className="font-extrabold text-slate-700">Frequency</label>
              <input
                type="text"
                value={frequency}
                onChange={(e) => setFrequency(e.target.value)}
                className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-bold text-slate-800"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="font-extrabold text-slate-700">Reviewer Notes</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Refined dosage details based on synthetic discharge protocol..."
              rows={2}
              className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium text-slate-800"
            />
          </div>

          <div className="pt-2 border-t border-slate-100 flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2.5 rounded-xl border border-slate-200 text-slate-700 font-extrabold text-xs hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="px-5 py-2.5 rounded-xl bg-cyan-700 hover:bg-cyan-800 text-white font-extrabold text-xs transition-colors shadow-xs flex items-center gap-1.5"
            >
              <Check className="w-4 h-4" />
              <span>{isSubmitting ? 'Saving...' : 'Save & Approve Edit'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// ----------------------------------------------------
// 3. REJECT MODAL (Requires Reason)
// ----------------------------------------------------
interface RejectModalProps {
  isOpen: boolean;
  onClose: () => void;
  review: ReviewItem;
  onConfirm: (rejectionReason: string) => Promise<void>;
}

export const RejectModal: React.FC<RejectModalProps> = ({
  isOpen,
  onClose,
  review,
  onConfirm,
}) => {
  const [reason, setReason] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-xs flex items-center justify-center p-4 select-none">
      <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 space-y-5 animate-in fade-in zoom-in duration-200">
        <div className="flex items-start justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-rose-100 text-rose-800 flex items-center justify-center shrink-0 border border-rose-300">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
                Reject Follow-up Action?
              </h3>
              <p className="text-xs text-slate-500 font-medium">
                Rejected tasks will not appear on the patient dashboard.
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-700">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="space-y-2 text-xs">
          <label className="font-extrabold text-slate-800">
            Reason for Rejection <span className="text-rose-600">*</span>
          </label>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            required
            placeholder="Instruction is clinically ambiguous or redundant with primary treatment plan..."
            rows={3}
            className="w-full p-3 bg-slate-50 border border-slate-200 rounded-xl font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-rose-500/40"
          />
        </div>

        <div className="pt-2 flex items-center justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2.5 rounded-xl border border-slate-200 text-slate-700 font-extrabold text-xs hover:bg-slate-100"
          >
            Cancel
          </button>
          <button
            onClick={async () => {
              if (!reason.trim()) return;
              setIsSubmitting(true);
              await onConfirm(reason);
              setIsSubmitting(false);
            }}
            disabled={!reason.trim() || isSubmitting}
            className="px-5 py-2.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-extrabold text-xs transition-colors shadow-xs disabled:opacity-40"
          >
            {isSubmitting ? 'Rejecting...' : 'Reject Action'}
          </button>
        </div>
      </div>
    </div>
  );
};
