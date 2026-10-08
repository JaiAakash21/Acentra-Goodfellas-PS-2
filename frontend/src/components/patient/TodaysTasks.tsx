'use client';

import React from 'react';
import { Sun, Sunset, Moon, Check, ChevronRight } from 'lucide-react';
import { CareTask, TimeOfDay } from '@/types/task';
import { useLanguage } from '@/locales/LanguageContext';

interface TodaysTasksProps {
  tasks: CareTask[];
  onToggleStatus: (taskId: string) => void;
  onOpenEvidence: (taskId: string) => void;
}

export const TodaysTasks: React.FC<TodaysTasksProps> = ({
  tasks,
  onToggleStatus,
  onOpenEvidence,
}) => {
  const { t } = useLanguage();

  // Filter tasks for today's date
  const today = new Date().toISOString().slice(0, 10);
  const todaysTasks = tasks.filter((task) => task.date === today);

  const completedCount = todaysTasks.filter((task) => task.status === 'COMPLETED').length;
  const totalCount = todaysTasks.length;

  const groupTasksByTime = (timeOfDay: TimeOfDay) => {
    return todaysTasks.filter((task) => task.timeOfDay === timeOfDay);
  };

  const sections: { key: TimeOfDay; label: string; icon: any }[] = [
    { key: 'Morning', label: t.morning, icon: Sun },
    { key: 'Afternoon', label: t.afternoon, icon: Sun },
    { key: 'Evening', label: t.evening, icon: Sunset },
    { key: 'Night', label: t.night, icon: Moon },
  ];

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-bold text-slate-900 text-base tracking-tight">
            {t.todaysTasks}
          </h3>
          <p className="text-xs text-slate-400 font-medium mt-0.5">Wed, 8 Oct 2026</p>
        </div>

        {/* Progress Counter */}
        <div className="text-right">
          <span className="text-xs font-bold text-emerald-700 bg-emerald-50 border border-emerald-100 px-2.5 py-1 rounded-full">
            {completedCount} of {totalCount} completed
          </span>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
        <div
          className="bg-emerald-500 h-full rounded-full transition-all duration-300"
          style={{ width: `${totalCount > 0 ? (completedCount / totalCount) * 100 : 0}%` }}
        ></div>
      </div>

      {/* Time Grouped Lists */}
      <div className="space-y-4 pt-1">
        {sections.map((sec) => {
          const secTasks = groupTasksByTime(sec.key);
          if (secTasks.length === 0) return null;

          const secCompleted = secTasks.filter((t) => t.status === 'COMPLETED').length;
          const Icon = sec.icon;

          return (
            <div key={sec.key} className="space-y-2">
              {/* Section Header */}
              <div className="flex items-center justify-between text-xs font-bold text-slate-700 bg-slate-50 px-2.5 py-1 rounded-lg">
                <div className="flex items-center gap-1.5">
                  <Icon className="w-3.5 h-3.5 text-amber-500" />
                  <span>{sec.label}</span>
                </div>
                <span className="text-[11px] text-slate-400 font-semibold">
                  {secCompleted} of {secTasks.length}
                </span>
              </div>

              {/* Task Items */}
              <div className="space-y-1.5">
                {secTasks.map((task) => {
                  const isDone = task.status === 'COMPLETED';

                  return (
                    <div
                      key={task.id}
                      className={`p-2.5 rounded-xl border transition-all flex items-center justify-between gap-3 ${
                        isDone
                          ? 'bg-emerald-50/40 border-emerald-100/80 text-slate-500'
                          : 'bg-white border-slate-200/80 hover:border-slate-300 text-slate-800'
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        {/* Checkbox */}
                        <button
                          onClick={() => onToggleStatus(task.id)}
                          className={`w-5 h-5 rounded-md flex items-center justify-center transition-all shrink-0 ${
                            isDone
                              ? 'bg-emerald-500 text-white shadow-sm'
                              : 'border-2 border-slate-300 hover:border-emerald-500 bg-white'
                          }`}
                        >
                          {isDone && <Check className="w-3.5 h-3.5 stroke-[3]" />}
                        </button>

                        <span
                          className={`text-xs font-semibold ${
                            isDone ? 'line-through text-slate-400' : 'text-slate-800'
                          }`}
                        >
                          {task.title}
                        </span>
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        <span className="text-[10px] font-mono text-slate-400 font-medium">
                          {task.time}
                        </span>
                        <button
                          onClick={() => onOpenEvidence(task.id)}
                          className="text-slate-400 hover:text-cyan-600 p-0.5"
                          title="View Evidence"
                        >
                          <ChevronRight className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
