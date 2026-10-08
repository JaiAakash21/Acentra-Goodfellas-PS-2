'use client';

import React from 'react';
import { ChevronLeft, ChevronRight, Calendar as CalendarIcon } from 'lucide-react';
import { CareTask } from '@/types/task';
import { useLanguage } from '@/locales/LanguageContext';

interface MiniCalendarProps {
  selectedDate: string; // YYYY-MM-DD (e.g. 2026-10-08)
  onSelectDate: (date: string) => void;
  tasks: CareTask[];
}

export const MiniCalendar: React.FC<MiniCalendarProps> = ({
  selectedDate,
  onSelectDate,
  tasks,
}) => {
  const { t } = useLanguage();

  // Days of October 2026 matrix (October 2026 starts on Thursday Oct 1)
  // Prev month September ends on Wed 30th (28, 29, 30)
  const prevMonthDays = [28, 29, 30];
  const octDays = Array.from({ length: 31 }, (_, i) => i + 1);
  const nextMonthDays = [1];

  // Dates with tasks map
  const taskDates = new Set(
    tasks
      .map((task) => task.date)
      .filter((date): date is string => typeof date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(date))
      .map((date) => parseInt(date.split('-')[2], 10))
  );

  const selectedDay = parseInt(selectedDate.split('-')[2]);

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold text-slate-900 text-sm tracking-tight flex items-center gap-2">
          <CalendarIcon className="w-4 h-4 text-cyan-600" />
          <span>{t.followUpCalendar}</span>
        </h3>
      </div>

      {/* Month Navigation */}
      <div className="flex items-center justify-between mb-3 px-1">
        <button className="p-1 rounded-lg hover:bg-slate-100 text-slate-500">
          <ChevronLeft className="w-4 h-4" />
        </button>
        <span className="text-xs font-bold text-slate-800">October 2026</span>
        <button className="p-1 rounded-lg hover:bg-slate-100 text-slate-500">
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* Day Headers */}
      <div className="grid grid-cols-7 text-center text-[11px] font-bold text-slate-400 mb-2">
        <span>Mon</span>
        <span>Tue</span>
        <span>Wed</span>
        <span>Thu</span>
        <span>Fri</span>
        <span>Sat</span>
        <span>Sun</span>
      </div>

      {/* Days Grid */}
      <div className="grid grid-cols-7 text-center text-xs gap-y-1">
        {/* Previous Month Days */}
        {prevMonthDays.map((d) => (
          <span key={`prev-${d}`} className="py-1.5 text-slate-300 font-medium select-none">
            {d}
          </span>
        ))}

        {/* October Days */}
        {octDays.map((d) => {
          const dateStr = `2026-10-${d < 10 ? '0' + d : d}`;
          const isSelected = d === selectedDay;
          const hasTask = taskDates.has(d);

          return (
            <button
              key={`oct-${d}`}
              onClick={() => onSelectDate(dateStr)}
              className={`py-1.5 relative font-semibold rounded-full transition-all flex flex-col items-center justify-center mx-auto w-8 h-8 ${
                isSelected
                  ? 'bg-[#00d8f6] text-slate-950 font-black shadow-md shadow-cyan-400/40 ring-2 ring-cyan-200'
                  : 'text-slate-700 hover:bg-slate-100'
              }`}
            >
              <span>{d}</span>

              {/* Indicator Dot for tasks */}
              {hasTask && !isSelected && (
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-600 absolute bottom-0.5"></span>
              )}
            </button>
          );
        })}

        {/* Next Month Days */}
        {nextMonthDays.map((d) => (
          <span key={`next-${d}`} className="py-1.5 text-slate-300 font-medium select-none">
            {d}
          </span>
        ))}
      </div>
    </div>
  );
};
