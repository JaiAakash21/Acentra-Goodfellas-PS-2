'use client';

import React from 'react';
import { Calendar, CheckCircle2, Clock, FileText, MapPin, UserCheck, Stethoscope, Activity, Pill, AlertTriangle } from 'lucide-react';
import { CareTask } from '@/types/task';

interface TaskCardProps {
  task: CareTask;
  onOpenEvidence: () => void;
  onOpenProvider?: () => void;
  onToggleStatus: () => void;
}

export const TaskCard: React.FC<TaskCardProps> = ({
  task,
  onOpenEvidence,
  onOpenProvider,
  onToggleStatus,
}) => {
  const getTaskIcon = () => {
    switch (task.type) {
      case 'APPOINTMENT':
        return <Calendar className="w-5 h-5 text-cyan-600" />;
      case 'TEST':
        return <Activity className="w-5 h-5 text-purple-600" />;
      case 'MEDICATION':
        return <Pill className="w-5 h-5 text-amber-600" />;
      case 'WOUND_CARE':
        return <AlertTriangle className="w-5 h-5 text-orange-600" />;
      default:
        return <FileText className="w-5 h-5 text-slate-600" />;
    }
  };

  const isCompleted = task.status === 'COMPLETED';

  return (
    <div
      className={`bg-white rounded-2xl p-5 border transition-all select-none shadow-xs hover:shadow-sm flex flex-col justify-between space-y-4 ${
        isCompleted
          ? 'border-emerald-200 bg-emerald-50/10'
          : 'border-slate-200 hover:border-cyan-300'
      }`}
    >
      <div className="space-y-3">
        {/* Header Badges & Icon */}
        <div className="flex items-start justify-between gap-3">
          <div className="w-10 h-10 rounded-xl bg-slate-50 flex items-center justify-center shrink-0 border border-slate-100">
            {getTaskIcon()}
          </div>

          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono text-slate-400 font-bold uppercase">
              {task.type.replace('_', ' ')}
            </span>

            <span
              className={`text-[9px] font-extrabold uppercase px-2.5 py-0.5 rounded-full ${
                isCompleted
                  ? 'bg-emerald-100 text-emerald-800'
                  : 'bg-cyan-100 text-cyan-800'
              }`}
            >
              {task.status}
            </span>
          </div>
        </div>

        {/* Title & Description */}
        <div>
          <h4 className="text-sm font-extrabold text-slate-900 leading-snug">
            {task.title}
          </h4>
          <p className="text-xs text-slate-500 mt-1 line-clamp-2 leading-relaxed">
            {task.description}
          </p>
        </div>

        {/* Due Date & Extra Info */}
        <div className="flex items-center gap-3 text-xs font-semibold text-slate-500 pt-1 flex-wrap">
          <div className="flex items-center gap-1 text-[11px]">
            <Clock className="w-3.5 h-3.5 text-slate-400" />
            <span>Due Date: <strong className="text-slate-800">{task.date}</strong></span>
          </div>

          {task.location && (
            <div className="flex items-center gap-1 text-[11px] truncate">
              <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
              <span className="truncate">{task.location}</span>
            </div>
          )}

          {task.frequency && (
            <span className="text-[10px] font-bold text-cyan-800 bg-cyan-50 px-2 py-0.5 rounded-md border border-cyan-100">
              {task.frequency}
            </span>
          )}
        </div>
      </div>

      {/* Footer Action Buttons */}
      <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-1.5">
          <button
            onClick={onOpenEvidence}
            className="text-[11px] font-extrabold text-cyan-700 hover:text-cyan-800 bg-cyan-50 hover:bg-cyan-100 border border-cyan-200/80 px-2.5 py-1.5 rounded-lg transition-colors flex items-center gap-1"
          >
            <FileText className="w-3 h-3 text-cyan-600" />
            <span>Source Evidence</span>
          </button>

          {onOpenProvider && (
            <button
              onClick={onOpenProvider}
              className="text-[11px] font-semibold text-slate-600 hover:text-slate-900 bg-slate-50 hover:bg-slate-100 border border-slate-200 px-2.5 py-1.5 rounded-lg transition-colors flex items-center gap-1"
            >
              <UserCheck className="w-3 h-3 text-slate-400" />
              <span>Nearby Provider</span>
            </button>
          )}
        </div>

        {isCompleted ? (
          <button
            onClick={onToggleStatus}
            className="text-[11px] font-extrabold text-emerald-700 bg-emerald-50 border border-emerald-200 px-3 py-1.5 rounded-lg flex items-center gap-1 hover:bg-emerald-100 transition-colors"
          >
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
            <span>Completed</span>
          </button>
        ) : (
          <button
            onClick={onToggleStatus}
            className="text-[11px] font-extrabold text-slate-950 bg-[#00d2eb] hover:bg-[#00be00] px-3.5 py-1.5 rounded-lg shadow-xs transition-colors flex items-center gap-1"
          >
            <CheckCircle2 className="w-3.5 h-3.5 text-slate-950" />
            <span>Mark Done</span>
          </button>
        )}
      </div>
    </div>
  );
};
