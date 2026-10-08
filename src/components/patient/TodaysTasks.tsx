'use client';

import React from 'react';
import { Sun, Sunset, Moon, ChevronRight, Check } from 'lucide-react';
import { CareTask } from '@/types/task';

interface TodaysTasksProps {
  tasks: CareTask[];
  onToggleStatus: (taskId: string) => void;
  onOpenEvidence: (taskId: string) => void;
}

export const TodaysTasks: React.FC<TodaysTasksProps> = ({
  onToggleStatus,
}) => {
  const todayChecklist = [
    {
      period: 'Morning',
      completedCount: '2 of 2',
      icon: <Sun className="w-3.5 h-3.5 text-amber-500" />,
      items: [
        { id: 'today-1', title: 'Take Aspirin 75 mg', time: '08:00 AM', completed: true },
        { id: 'today-2', title: 'Take Clopidogrel 75 mg', time: '09:00 AM', completed: true },
      ],
    },
    {
      period: 'Afternoon',
      completedCount: '0 of 1',
      icon: <Sun className="w-3.5 h-3.5 text-orange-500" />,
      items: [
        { id: 'today-3', title: 'Wound site inspection & dressing', time: '02:00 PM', completed: false },
      ],
    },
    {
      period: 'Evening',
      completedCount: '1 of 1',
      icon: <Sunset className="w-3.5 h-3.5 text-amber-600" />,
      items: [
        { id: 'today-4', title: 'Take Atorvastatin 40 mg', time: '08:00 PM', completed: true },
      ],
    },
    {
      period: 'Night',
      completedCount: '0 of 1',
      icon: <Moon className="w-3.5 h-3.5 text-indigo-500" />,
      items: [
        { id: 'today-5', title: 'Take additional medication (if prescribed)', time: '10:00 PM', completed: false },
      ],
    },
  ];

  return (
    <div className="bg-white rounded-2xl p-5 shadow-xs border border-slate-200 space-y-4 select-none">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div>
          <h3 className="font-extrabold text-sm text-slate-900">
            Today's Tasks
          </h3>
          <p className="text-[11px] text-slate-400 font-medium mt-0.5">
            Wed, 8 Oct 2026
          </p>
        </div>

        <div className="text-right space-y-1">
          <span className="text-[11px] font-bold text-slate-700">
            3 of 5 completed
          </span>
          <div className="w-24 bg-slate-100 h-1.5 rounded-full overflow-hidden">
            <div className="bg-emerald-500 h-full w-[60%] rounded-full"></div>
          </div>
        </div>
      </div>

      {/* Checklist Sections */}
      <div className="space-y-3">
        {todayChecklist.map((group, idx) => (
          <div key={idx} className="space-y-1.5">
            <div className="flex items-center justify-between text-[11px] font-extrabold text-slate-700">
              <div className="flex items-center gap-1.5">
                {group.icon}
                <span>{group.period}</span>
              </div>
              <span className="text-slate-400 text-[10px] font-mono">
                {group.completedCount}
              </span>
            </div>

            <div className="space-y-1.5">
              {group.items.map((item) => (
                <div
                  key={item.id}
                  onClick={() => onToggleStatus(item.id)}
                  className={`p-2.5 rounded-xl border transition-all cursor-pointer flex items-center justify-between gap-2 text-xs ${
                    item.completed
                      ? 'bg-emerald-50/40 border-emerald-200/80 text-slate-700'
                      : 'bg-white border-slate-200 text-slate-900 hover:border-cyan-300'
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div
                      className={`w-4 h-4 rounded flex items-center justify-center shrink-0 border ${
                        item.completed
                          ? 'bg-emerald-600 border-emerald-600 text-white'
                          : 'border-slate-300 bg-white'
                      }`}
                    >
                      {item.completed && <Check className="w-3 h-3 stroke-[3]" />}
                    </div>
                    <span
                      className={`text-[11px] font-bold truncate ${
                        item.completed ? 'line-through text-slate-500' : 'text-slate-900'
                      }`}
                    >
                      {item.title}
                    </span>
                  </div>

                  <div className="flex items-center gap-1 text-[10px] text-slate-400 font-mono shrink-0">
                    <span>{item.time}</span>
                    <ChevronRight className="w-3.5 h-3.5 text-slate-300" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
