'use client';

import React from 'react';
import { ShieldAlert, AlertTriangle, AlertCircle, CheckCircle2 } from 'lucide-react';

interface ReviewQueueHeaderProps {
  needsReviewCount: number;
  highPriorityCount: number;
  criticalCount: number;
  resolvedTodayCount: number;
}

export const ReviewQueueHeader: React.FC<ReviewQueueHeaderProps> = ({
  needsReviewCount,
  highPriorityCount,
  criticalCount,
  resolvedTodayCount,
}) => {
  const cards = [
    {
      label: 'NEEDS REVIEW',
      value: needsReviewCount,
      icon: <AlertTriangle className="w-5 h-5 text-amber-400" />,
      valueColor: 'text-amber-400',
      borderColor: 'border-amber-500/30',
      bg: 'bg-[#0f283e]',
    },
    {
      label: 'HIGH PRIORITY',
      value: highPriorityCount,
      icon: <AlertCircle className="w-5 h-5 text-orange-400" />,
      valueColor: 'text-orange-400',
      borderColor: 'border-orange-500/30',
      bg: 'bg-[#0f283e]',
    },
    {
      label: 'CRITICAL',
      value: criticalCount,
      icon: <ShieldAlert className="w-5 h-5 text-rose-400" />,
      valueColor: 'text-rose-400',
      borderColor: 'border-rose-500/30',
      bg: 'bg-[#0f283e]',
    },
    {
      label: 'RESOLVED TODAY',
      value: resolvedTodayCount,
      icon: <CheckCircle2 className="w-5 h-5 text-emerald-400" />,
      valueColor: 'text-emerald-400',
      borderColor: 'border-emerald-500/30',
      bg: 'bg-[#0f283e]',
    },
  ];

  return (
    <div className="space-y-6 select-none">
      {/* Title & Subtitle */}
      <div className="bg-[#0b1e32] text-white p-6 rounded-2xl border border-slate-800 shadow-md">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-400/30 flex items-center justify-center text-cyan-400 shrink-0">
            <ShieldAlert className="w-6 h-6 text-cyan-400" />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-black uppercase bg-cyan-900/80 text-cyan-300 px-2 py-0.5 rounded border border-cyan-500/30">
                HUMAN-IN-THE-LOOP SAFETY GATEWAY
              </span>
              <span className="text-xs text-slate-400 font-mono hidden sm:inline">
                Clinical Governance & Evidence Lineage
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-black tracking-tight text-white mt-1">
              Human Review Queue
            </h1>
            <p className="text-xs text-slate-400 font-medium mt-0.5">
              Review AI-generated follow-up actions that require human validation before they are published to the patient.
            </p>
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {cards.map((card, idx) => (
          <div
            key={idx}
            className={`${card.bg} ${card.borderColor} text-white rounded-2xl p-5 border shadow-xs flex items-center justify-between gap-4`}
          >
            <div className="space-y-1">
              <div className="text-[10px] font-extrabold text-slate-400 tracking-wider uppercase">
                {card.label}
              </div>
              <div className={`text-3xl font-black ${card.valueColor}`}>{card.value}</div>
            </div>

            <div className="w-11 h-11 rounded-xl bg-slate-800/80 flex items-center justify-center shrink-0 border border-slate-700">
              {card.icon}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
