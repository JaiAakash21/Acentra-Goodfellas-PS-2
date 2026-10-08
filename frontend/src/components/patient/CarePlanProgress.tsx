'use client';

import React from 'react';
import { TrendingUp } from 'lucide-react';
import { useLanguage } from '@/locales/LanguageContext';

interface CarePlanProgressProps {
  completedCount: number;
  totalCount: number;
  pendingCount: number;
  underReviewCount: number;
  percentage: number;
}

export const CarePlanProgress: React.FC<CarePlanProgressProps> = ({
  completedCount,
  totalCount,
  pendingCount,
  underReviewCount,
  percentage,
}) => {
  const { t } = useLanguage();

  return (
    <div className="w-full bg-[#0d2137] text-white rounded-2xl p-5 border border-slate-800 shadow-md">
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
        {/* Left Side Progress Bar */}
        <div className="md:col-span-7 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-cyan-400" />
              <h2 className="text-sm font-semibold text-slate-200">
                {t.overallCarePlanProgress}
              </h2>
            </div>
            <span className="text-base font-extrabold text-cyan-300">
              {percentage}% {t.completed}
            </span>
          </div>

          <div className="w-full bg-slate-800 h-3 rounded-full overflow-hidden p-0.5 border border-slate-700">
            <div
              className="bg-gradient-to-r from-teal-400 to-[#00d8f6] h-full rounded-full transition-all duration-500 shadow-sm shadow-cyan-400/50"
              style={{ width: `${Math.max(percentage, 5)}%` }}
            ></div>
          </div>
        </div>

        {/* Right Side Metric Counters */}
        <div className="md:col-span-5 grid grid-cols-3 gap-2 border-t md:border-t-0 md:border-l border-slate-700/80 pt-4 md:pt-0 md:pl-6 text-center">
          <div>
            <div className="text-xs text-slate-400 font-medium">{t.pending}</div>
            <div className="text-2xl font-black text-cyan-300 mt-0.5">
              {pendingCount}
            </div>
          </div>
          <div className="border-l border-r border-slate-700/80 px-2">
            <div className="text-xs text-slate-400 font-medium">{t.completed}</div>
            <div className="text-2xl font-black text-emerald-400 mt-0.5">
              {completedCount}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400 font-medium">{t.underReview}</div>
            <div className="text-2xl font-black text-slate-200 mt-0.5">
              {underReviewCount}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
