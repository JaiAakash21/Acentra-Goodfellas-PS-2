'use client';

import React, { useState } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import { CareTask } from '@/types/task';
import { TaskCard } from './TaskCard';
import { useLanguage } from '@/locales/LanguageContext';

interface TaskSectionProps {
  tasks: CareTask[];
  onOpenEvidence: (taskId: string) => void;
  onOpenProvider: (providerId: string) => void;
  onToggleStatus: (taskId: string) => void;
}

export const TaskSection: React.FC<TaskSectionProps> = ({
  tasks,
  onOpenEvidence,
  onOpenProvider,
  onToggleStatus,
}) => {
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState<string>('ALL');

  const mainTasks = tasks.filter((task) => !task.id.startsWith('today-'));

  const filterTabs = [
    { id: 'ALL', label: t.filterAll },
    { id: 'PENDING', label: t.filterPending },
    { id: 'COMPLETED', label: t.filterCompleted },
    { id: 'NEEDS_REVIEW', label: t.filterNeedsReview },
    { id: 'APPOINTMENT', label: t.filterAppointment },
    { id: 'TEST', label: t.filterTest },
  ];

  const filteredTasks = mainTasks.filter((task) => {
    if (activeTab === 'ALL') return true;
    if (activeTab === 'PENDING') return task.status === 'PENDING';
    if (activeTab === 'COMPLETED') return task.status === 'COMPLETED';
    if (activeTab === 'NEEDS_REVIEW') return task.status === 'NEEDS_REVIEW';
    if (activeTab === 'APPOINTMENT') return task.type === 'APPOINTMENT';
    if (activeTab === 'TEST') return task.type === 'TEST';
    return true;
  });

  return (
    <div className="space-y-4 select-none">
      {/* Header & Filter Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
            Actionable Follow-Up Tasks
          </h3>
          <p className="text-xs text-slate-500 font-medium">
            Each task is verified with exact clinical citations and evidence
          </p>
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-xl border border-slate-200 overflow-x-auto no-scrollbar">
          {filterTabs.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-3 py-1.5 text-[11px] font-extrabold rounded-lg transition-all uppercase ${
                  isActive
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-white'
                }`}
              >
                {tab.label}
              </button>
            );
          })}
          <div className="p-1.5 text-slate-400">
            <SlidersHorizontal className="w-3.5 h-3.5" />
          </div>
        </div>
      </div>

      {/* 2x2 Grid of Task Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {filteredTasks.length === 0 ? (
          <div className="col-span-full bg-white rounded-2xl p-8 text-center border border-slate-200">
            <p className="text-xs font-semibold text-slate-500">
              No care tasks match the selected filter.
            </p>
          </div>
        ) : (
          filteredTasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              onOpenEvidence={() => onOpenEvidence(task.id)}
              onOpenProvider={
                task.providerId ? () => onOpenProvider(task.providerId!) : undefined
              }
              onToggleStatus={() => onToggleStatus(task.id)}
            />
          ))
        )}
      </div>
    </div>
  );
};
