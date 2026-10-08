'use client';

import React from 'react';
import { Users, AlertTriangle, FileText, CheckCircle2 } from 'lucide-react';

interface HospitalSummaryCardsProps {
  activeCasesCount: number;
  pendingReviewsCount: number;
  tasksGeneratedCount: number;
  criticalItemsCount: number;
}

export const HospitalSummaryCards: React.FC<HospitalSummaryCardsProps> = ({
  activeCasesCount,
  pendingReviewsCount,
  tasksGeneratedCount,
  criticalItemsCount,
}) => {
  const cards = [
    {
      title: 'ACTIVE CASES',
      value: activeCasesCount,
      subtitle: 'Hospital inpatient & discharge cases',
      icon: <Users className="w-5 h-5 text-cyan-400" />,
      cardBg: 'bg-[#0f283e]',
      borderColor: 'border-slate-800',
      valueColor: 'text-cyan-400',
    },
    {
      title: 'PENDING REVIEWS',
      value: pendingReviewsCount,
      subtitle: 'Ambiguous clinical items flagged',
      icon: <AlertTriangle className="w-5 h-5 text-amber-400" />,
      cardBg: 'bg-[#0f283e]',
      borderColor: 'border-amber-500/30',
      valueColor: 'text-amber-400',
    },
    {
      title: 'TASKS GENERATED',
      value: tasksGeneratedCount,
      subtitle: 'Extracted care actions & milestones',
      icon: <FileText className="w-5 h-5 text-emerald-400" />,
      cardBg: 'bg-[#0f283e]',
      borderColor: 'border-slate-800',
      valueColor: 'text-emerald-400',
    },
    {
      title: 'CRITICAL ITEMS',
      value: criticalItemsCount,
      subtitle: 'Emergency warning criteria identified',
      icon: <CheckCircle2 className="w-5 h-5 text-rose-400" />,
      cardBg: 'bg-[#0f283e]',
      borderColor: 'border-rose-500/30',
      valueColor: 'text-rose-400',
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 select-none">
      {cards.map((card, idx) => (
        <div
          key={idx}
          className={`${card.cardBg} ${card.borderColor} text-white rounded-2xl p-4 sm:p-5 border shadow-sm flex items-center justify-between gap-4`}
        >
          <div className="space-y-1">
            <div className="text-[10px] font-extrabold text-slate-400 tracking-wider uppercase">
              {card.title}
            </div>
            <div className={`text-2xl sm:text-3xl font-black ${card.valueColor}`}>
              {card.value}
            </div>
            <div className="text-[11px] text-slate-400 font-medium leading-tight">
              {card.subtitle}
            </div>
          </div>

          <div className="w-11 h-11 rounded-xl bg-slate-800/80 flex items-center justify-center shrink-0 border border-slate-700">
            {card.icon}
          </div>
        </div>
      ))}
    </div>
  );
};
