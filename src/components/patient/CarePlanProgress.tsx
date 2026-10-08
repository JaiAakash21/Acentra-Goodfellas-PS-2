'use client';

import React from 'react';
import { TrendingUp } from 'lucide-react';

interface CarePlanProgressProps {
  completedCount: number;
  totalCount: number;
  pendingCount: number;
  underReviewCount: number;
  percentage: number;
}

export const CarePlanProgress: React.FC<CarePlanProgressProps> = ({
  completedCount,
  pendingCount,
  underReviewCount,
  percentage,
}) => {
  return (
    <div className="bg-[#0e283b] text-white rounded-2xl p-5 shadow-md border border-slate-800 flex flex-col lg:flex-row lg:items-center justify-between gap-6 select-none">
      {/* Progress Track Left */}
      <div className="flex-1 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 font-extrabold text-sm text-slate-100">
            <TrendingUp className="w-4 h-4 text-cyan-400" />
            <span>Overall Care Plan Progress</span>
          </div>
          <span className="text-xs font-extrabold text-cyan-400 bg-[#153a54] px-3 py-1 rounded-lg border border-cyan-500/30">
            {percentage}% Completed
          </span>
        </div>

        {/* Bar */}
        <div className="w-full bg-[#16364d] h-3 rounded-full overflow-hidden p-0.5">
          <div
            className="bg-gradient-to-r from-cyan-400 to-teal-400 h-full rounded-full transition-all duration-500 shadow-xs"
            style={{ width: `${Math.min(100, Math.max(0, percentage))}%` }}
          ></div>
        </div>
      </div>

      {/* Metric Boxes Right */}
      <div className="grid grid-cols-3 gap-3 shrink-0">
        <div className="bg-[#143247] px-4 py-2.5 rounded-xl text-center min-w-[90px] border border-slate-700/60">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Pending
          </div>
          <div className="text-xl font-black text-cyan-400 mt-0.5">
            {pendingCount}
          </div>
        </div>

        <div className="bg-[#143247] px-4 py-2.5 rounded-xl text-center min-w-[90px] border border-slate-700/60">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Completed
          </div>
          <div className="text-xl font-black text-emerald-400 mt-0.5">
            {completedCount}
          </div>
        </div>

        <div className="bg-[#143247] px-4 py-2.5 rounded-xl text-center min-w-[90px] border border-slate-700/60">
          <div className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
            Under Review
          </div>
          <div className="text-xl font-black text-amber-400 mt-0.5">
            {underReviewCount}
          </div>
        </div>
      </div>
    </div>
  );
};
