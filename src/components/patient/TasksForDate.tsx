'use client';

import React from 'react';
import { ChevronRight, Pill, AlertTriangle } from 'lucide-react';
import { CareTask } from '@/types/task';

interface TasksForDateProps {
  selectedDate: string;
  tasks: CareTask[];
}

export const TasksForDate: React.FC<TasksForDateProps> = () => {
  const tasksForOct8 = [
    {
      title: 'Take morning medications',
      type: 'MEDICATION',
      badgeClass: 'bg-cyan-50 text-cyan-700 border-cyan-200',
      icon: <Pill className="w-3.5 h-3.5 text-cyan-600" />,
      time: '08:00 AM',
    },
    {
      title: 'Wound site inspection',
      type: 'WOUND CARE',
      badgeClass: 'bg-amber-50 text-amber-700 border-amber-200',
      icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />,
      time: '09:00 AM',
    },
    {
      title: 'Evening medications',
      type: 'MEDICATION',
      badgeClass: 'bg-cyan-50 text-cyan-700 border-cyan-200',
      icon: <Pill className="w-3.5 h-3.5 text-cyan-600" />,
      time: '06:00 PM',
    },
  ];

  return (
    <div className="bg-white rounded-2xl p-5 shadow-xs border border-slate-200 space-y-3 select-none">
      <div className="flex items-center justify-between">
        <h4 className="font-extrabold text-xs text-slate-900">
          Tasks for 8 Oct 2026
        </h4>
        <span className="text-[10px] font-bold text-cyan-700 bg-cyan-50 px-2 py-0.5 rounded-full border border-cyan-200">
          3 tasks
        </span>
      </div>

      <div className="space-y-2">
        {tasksForOct8.map((t, idx) => (
          <div
            key={idx}
            className="p-2.5 rounded-xl border border-slate-100 bg-slate-50/60 flex items-center justify-between gap-2 text-xs"
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-7 h-7 rounded-lg bg-white flex items-center justify-center shrink-0 border border-slate-200">
                {t.icon}
              </div>
              <div className="min-w-0">
                <div className="font-bold text-slate-900 text-[11px] leading-tight truncate">
                  {t.title}
                </div>
                <span className={`inline-block text-[8px] font-extrabold uppercase px-1.5 py-0.2 rounded border mt-0.5 ${t.badgeClass}`}>
                  {t.type}
                </span>
              </div>
            </div>

            <div className="flex items-center gap-1 text-[10px] text-slate-400 font-mono shrink-0">
              <span>{t.time}</span>
              <ChevronRight className="w-3.5 h-3.5 text-slate-300" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
