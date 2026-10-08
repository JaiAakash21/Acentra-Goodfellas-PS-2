'use client';

import React from 'react';
import { 
  Calendar, 
  Activity, 
  HeartHandshake, 
  Pill, 
  User, 
  FileText, 
  MapPin, 
  CheckCircle2, 
  Check, 
  Clock 
} from 'lucide-react';
import { CareTask, TaskType } from '@/types/task';
import { useLanguage } from '@/locales/LanguageContext';

interface TaskCardProps {
  task: CareTask;
  onOpenEvidence: (taskId: string) => void;
<<<<<<< HEAD
  onOpenProvider: (task: CareTask) => void;
=======
  onOpenProvider: (providerId: string) => void;
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  onToggleStatus: (taskId: string) => void;
}

export const TaskCard: React.FC<TaskCardProps> = ({
  task,
  onOpenEvidence,
  onOpenProvider,
  onToggleStatus,
}) => {
  const { t } = useLanguage();

  const getTypeStyle = (type: TaskType) => {
    switch (type) {
      case 'APPOINTMENT':
        return {
          icon: Calendar,
          bg: 'bg-blue-50',
          text: 'text-blue-700',
          border: 'border-blue-100',
          iconBg: 'bg-blue-100 text-blue-600',
        };
      case 'TEST':
        return {
          icon: Activity,
          bg: 'bg-purple-50',
          text: 'text-purple-700',
          border: 'border-purple-100',
          iconBg: 'bg-purple-100 text-purple-600',
        };
      case 'WOUND_CARE':
        return {
          icon: HeartHandshake,
          bg: 'bg-amber-50',
          text: 'text-amber-700',
          border: 'border-amber-100',
          iconBg: 'bg-amber-100 text-amber-600',
        };
      case 'MEDICATION':
        return {
          icon: Pill,
          bg: 'bg-[#fff7ed]',
          text: 'text-orange-700',
          border: 'border-orange-100',
          iconBg: 'bg-orange-100 text-orange-600',
        };
      case 'PHYSIOTHERAPY':
        return {
          icon: User,
          bg: 'bg-teal-50',
          text: 'text-teal-700',
          border: 'border-teal-100',
          iconBg: 'bg-teal-100 text-teal-600',
        };
      default:
        return {
          icon: FileText,
          bg: 'bg-slate-50',
          text: 'text-slate-700',
          border: 'border-slate-100',
          iconBg: 'bg-slate-100 text-slate-600',
        };
    };
  };

  const style = getTypeStyle(task.type);
  const Icon = style.icon;

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm hover:shadow-md transition-all flex flex-col justify-between h-full group">
      <div>
        {/* Card Top Row: Type Badge + Status Badge */}
        <div className="flex items-center justify-between gap-2 mb-3">
          <div className="flex items-center gap-2">
            <div className={`w-8 h-8 rounded-xl ${style.iconBg} flex items-center justify-center shrink-0`}>
              <Icon className="w-4 h-4" />
            </div>
            <span className={`text-[11px] font-bold tracking-wider uppercase ${style.text}`}>
              {task.type.replace('_', ' ')}
            </span>
          </div>

          {/* Status Badge */}
          {task.status === 'COMPLETED' && (
            <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-700 flex items-center gap-1">
              <Check className="w-3 h-3 stroke-[3]" />
              <span>COMPLETED</span>
            </span>
          )}
          {task.status === 'PENDING' && (
            <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-cyan-100 text-cyan-800">
              PENDING
            </span>
          )}
          {task.status === 'IN_PROGRESS' && (
            <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-violet-100 text-violet-800">
              IN PROGRESS
            </span>
          )}
          {task.status === 'NEEDS_REVIEW' && (
            <span className="text-[10px] font-bold px-2.5 py-1 rounded-full bg-amber-100 text-amber-800">
              UNDER REVIEW
            </span>
          )}
        </div>

        {/* Title */}
        <h3 className="text-base font-bold text-slate-900 group-hover:text-cyan-700 transition-colors leading-snug">
          {task.title}
        </h3>

        {/* Clinical Description */}
        <p className="text-xs text-slate-600 mt-1.5 leading-relaxed line-clamp-2">
          {task.description}
        </p>

        {/* Meta Info: Date & Location/Frequency */}
        <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between text-xs text-slate-500 font-medium gap-2">
          <div className="flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-slate-400" />
            <span>Due Date: <strong className="text-slate-700">{task.date}</strong></span>
          </div>

          {task.location && (
            <div className="flex items-center gap-1 text-slate-600 font-medium">
              <MapPin className="w-3.5 h-3.5 text-slate-400" />
              <span className="truncate max-w-[160px]">{task.location}</span>
            </div>
          )}

          {task.frequency && (
            <span className="text-[11px] font-semibold bg-slate-100 px-2 py-0.5 rounded-md text-slate-700">
              {task.frequency}
            </span>
          )}
        </div>
      </div>

      {/* Card Actions Footer */}
      <div className="mt-5 pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 flex-wrap">
          {/* Source Evidence Button */}
          <button
            onClick={() => onOpenEvidence(task.id)}
            className="text-xs font-semibold text-cyan-700 bg-cyan-50 hover:bg-cyan-100 px-3 py-1.5 rounded-xl transition-colors flex items-center gap-1.5"
          >
            <FileText className="w-3.5 h-3.5" />
            <span>{t.sourceEvidence}</span>
          </button>

          {/* Nearby Provider Button */}
          {task.providerId && (
            <button
<<<<<<< HEAD
              onClick={() => onOpenProvider(task)}
              className="text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 px-3 py-1.5 rounded-xl transition-colors flex items-center gap-1.5"
            >
              <MapPin className="w-3.5 h-3.5 text-slate-500" />
              <span className="truncate max-w-[150px]">
                {t.nearbyProvider} {task.doctorName ? `- ${task.doctorName}` : ''}
              </span>
=======
              onClick={() => onOpenProvider(task.providerId!)}
              className="text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 px-3 py-1.5 rounded-xl transition-colors flex items-center gap-1.5"
            >
              <MapPin className="w-3.5 h-3.5 text-slate-500" />
              <span>{t.nearbyProvider}</span>
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
            </button>
          )}
        </div>

        {/* Mark Done / Completed Button */}
        <div>
          {task.status === 'COMPLETED' ? (
            <button
              onClick={() => onToggleStatus(task.id)}
              className="text-xs font-bold text-emerald-700 bg-emerald-50 px-3.5 py-1.5 rounded-full flex items-center gap-1 hover:bg-emerald-100 transition-colors"
            >
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />
              <span>Completed</span>
            </button>
          ) : (
            <button
              onClick={() => onToggleStatus(task.id)}
              className="text-xs font-bold text-white bg-emerald-500 hover:bg-emerald-600 px-4 py-1.5 rounded-full shadow-sm transition-all hover:scale-105 active:scale-95 flex items-center gap-1"
            >
              <Check className="w-3.5 h-3.5 stroke-[3]" />
              <span>{t.markDone}</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
