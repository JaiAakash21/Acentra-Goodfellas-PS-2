'use client';

import React from 'react';
import { ChevronRight } from 'lucide-react';
import { CareTask } from '@/types/task';
import { useLanguage } from '@/locales/LanguageContext';

interface TasksForDateProps {
  selectedDate: string; // YYYY-MM-DD
  tasks: CareTask[];
}

export const TasksForDate: React.FC<TasksForDateProps> = ({ selectedDate, tasks }) => {
  const { t } = useLanguage();

  const dayTasks = tasks.filter((t) => t.date === selectedDate);
  const formattedDate = selectedDate.split('-').reverse().slice(0, 2).join(' ') + ' 2026';

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'MEDICATION':
        return 'text-cyan-700 bg-cyan-50 border-cyan-100';
      case 'WOUND_CARE':
        return 'text-amber-700 bg-amber-50 border-amber-100';
      case 'APPOINTMENT':
        return 'text-blue-700 bg-blue-50 border-blue-100';
      case 'TEST':
        return 'text-purple-700 bg-purple-50 border-purple-100';
      default:
        return 'text-slate-700 bg-slate-50 border-slate-100';
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm space-y-3">
      <div className="flex items-center justify-between">
        <h4 className="font-bold text-slate-900 text-sm">
          {t.tasksForDate} {formattedDate}
        </h4>
        <span className="text-[11px] font-bold text-cyan-700 bg-cyan-50 px-2 py-0.5 rounded-full">
          {dayTasks.length} {dayTasks.length === 1 ? 'task' : 'tasks'}
        </span>
      </div>

      {dayTasks.length === 0 ? (
        <p className="text-xs text-slate-400 py-2">No tasks scheduled for this date.</p>
      ) : (
        <div className="space-y-2">
          {dayTasks.map((task) => (
            <div
              key={task.id}
              className="p-2.5 rounded-xl border border-slate-100 hover:border-slate-200 bg-slate-50/50 flex items-center justify-between transition-colors group cursor-pointer"
            >
              <div className="flex items-center gap-2.5">
                <div className={`w-7 h-7 rounded-lg font-bold text-xs flex items-center justify-center border ${getTypeColor(task.type)}`}>
                  {task.type.charAt(0)}
                </div>
                <div>
                  <div className="text-xs font-bold text-slate-800 line-clamp-1 group-hover:text-cyan-700">
                    {task.title}
                  </div>
                  <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider">
                    {task.type.replace('_', ' ')}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-1">
                <span className="text-[11px] font-mono text-slate-400">
                  {task.time || 'All Day'}
                </span>
                <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:translate-x-0.5 transition-transform" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
