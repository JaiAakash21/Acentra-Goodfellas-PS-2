'use client';

import React, { useState } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import { CareTask } from '@/types/task';
import { TaskCard } from './TaskCard';
import { useLanguage } from '@/locales/LanguageContext';

interface TaskSectionProps {
  tasks: CareTask[];
  onOpenEvidence: (taskId: string) => void;
<<<<<<< HEAD
  onOpenProvider: (task: CareTask) => void;
=======
  onOpenProvider: (providerId: string) => void;
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  onToggleStatus: (taskId: string) => void;
}

export const TaskSection: React.FC<TaskSectionProps> = ({
  tasks,
  onOpenEvidence,
  onOpenProvider,
  onToggleStatus,
}) => {
  const { t } = useLanguage();
  const [activeFilter, setActiveFilter] = useState<string>('ALL');

  const filterTabs = [
    { key: 'ALL', label: t.filters.all },
    { key: 'PENDING', label: t.filters.pending },
    { key: 'IN_PROGRESS', label: t.filters.inProgress },
    { key: 'COMPLETED', label: t.filters.completed },
    { key: 'NEEDS_REVIEW', label: t.filters.underReview },
    { key: 'APPOINTMENT', label: t.filters.appointment },
    { key: 'TEST', label: t.filters.test },
  ];

  const filteredTasks = tasks.filter((task) => {
    if (activeFilter === 'ALL') return true;
    if (activeFilter === 'PENDING') return task.status === 'PENDING';
    if (activeFilter === 'IN_PROGRESS') return task.status === 'IN_PROGRESS';
    if (activeFilter === 'COMPLETED') return task.status === 'COMPLETED';
    if (activeFilter === 'NEEDS_REVIEW') return task.status === 'NEEDS_REVIEW';
    if (activeFilter === 'APPOINTMENT') return task.type === 'APPOINTMENT';
    if (activeFilter === 'TEST') return task.type === 'TEST';
    return true;
  });

  return (
    <div className="space-y-5">
      {/* Title & Filter Tabs Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            {t.actionableFollowUpTasks}
          </h2>
          <p className="text-xs text-slate-500 font-medium mt-0.5">
            {t.verifiedCitationsSub}
          </p>
        </div>

        {/* Filter Tabs Bar */}
        <div className="flex items-center gap-1.5 bg-slate-100 p-1.5 rounded-2xl overflow-x-auto border border-slate-200/60 max-w-full">
          {filterTabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveFilter(tab.key)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all whitespace-nowrap ${
                activeFilter === tab.key
                  ? 'bg-white text-slate-900 shadow-sm'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              {tab.label}
            </button>
          ))}
          <button className="p-1.5 text-slate-400 hover:text-slate-700 rounded-lg">
            <SlidersHorizontal className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Task Cards Grid */}
      {filteredTasks.length === 0 ? (
        <div className="bg-white rounded-2xl border border-dashed border-slate-200 p-12 text-center text-slate-400">
          <p className="text-sm font-medium">No tasks found for this filter.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredTasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              onOpenEvidence={onOpenEvidence}
              onOpenProvider={onOpenProvider}
              onToggleStatus={onToggleStatus}
            />
          ))}
        </div>
      )}
    </div>
  );
};
