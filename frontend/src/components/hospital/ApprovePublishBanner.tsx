'use client';

import React from 'react';
import { CheckCircle2, Send, ArrowRight } from 'lucide-react';

interface ApprovePublishBannerProps {
  onApproveAndPublish: () => void;
  isPublished: boolean;
  hasPendingReviews: boolean;
}

export const ApprovePublishBanner: React.FC<ApprovePublishBannerProps> = ({
  onApproveAndPublish,
  isPublished,
  hasPendingReviews,
}) => {
  if (hasPendingReviews) {
    return (
      <div className="bg-[#122e47] text-white rounded-2xl p-5 border border-amber-500/40 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4 select-none">
        <div className="space-y-0.5">
          <div className="text-xs font-black text-amber-400 uppercase tracking-wider">
            CANNOT PUBLISH YET
          </div>
          <p className="text-xs text-slate-300">
            All flagged clinical safety review items must be resolved by the coordinator before publishing.
          </p>
        </div>
      </div>
    );
  }

  if (isPublished) {
    return (
      <div className="bg-emerald-950/80 text-emerald-200 rounded-2xl p-5 border border-emerald-500/40 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4 select-none">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center shrink-0 border border-emerald-500/30">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <div className="text-sm font-black text-white">
              ✓ Follow-up Plan Published Successfully
            </div>
            <p className="text-xs text-emerald-300/80">
              The verified follow-up plan is now live on the Patient Dashboard.
            </p>
          </div>
        </div>

        <a
          href="/patient"
          target="_blank"
          rel="noopener noreferrer"
          className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-black text-xs px-5 py-2.5 rounded-xl transition-all flex items-center gap-2 shadow-sm shrink-0"
        >
          <span>Open Patient Dashboard</span>
          <ArrowRight className="w-4 h-4" />
        </a>
      </div>
    );
  }

  return (
    <div className="bg-[#0b1e32] text-white rounded-2xl p-6 border border-cyan-500/40 shadow-lg flex flex-col sm:flex-row sm:items-center justify-between gap-4 select-none">
      <div className="flex items-center gap-3.5">
        <div className="w-11 h-11 rounded-2xl bg-cyan-500/20 text-cyan-400 flex items-center justify-center shrink-0 border border-cyan-500/30 shadow-xs">
          <CheckCircle2 className="w-6 h-6 text-cyan-300" />
        </div>
        <div>
          <div className="text-xs font-black text-cyan-400 uppercase tracking-widest">
            ✓ FOLLOW-UP PLAN READY FOR PUBLICATION
          </div>
          <p className="text-xs text-slate-300 font-medium">
            All clinical citations verified. Publish to sync directly with patient's mobile & desktop dashboard.
          </p>
        </div>
      </div>

      <button
        onClick={onApproveAndPublish}
        className="bg-[#00d2eb] hover:bg-[#00be00] text-slate-950 font-black text-sm px-7 py-3.5 rounded-xl transition-all flex items-center justify-center gap-2 shadow-md shadow-cyan-500/30 active:scale-95 shrink-0"
      >
        <Send className="w-4 h-4 fill-slate-950 text-slate-950" />
        <span>Approve & Publish to Patient</span>
      </button>
    </div>
  );
};
