'use client';

import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { CareTask } from '@/types/task';

interface MiniCalendarProps {
  selectedDate: string;
  onSelectDate: (date: string) => void;
  tasks: CareTask[];
}

export const MiniCalendar: React.FC<MiniCalendarProps> = ({
  selectedDate,
  onSelectDate,
  tasks,
}) => {
  const daysOfWeek = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  const calendarDays = [
    { day: 28, isCurrentMonth: false, fullDate: '2026-09-28' },
    { day: 29, isCurrentMonth: false, fullDate: '2026-09-29' },
    { day: 30, isCurrentMonth: false, fullDate: '2026-09-30' },
    { day: 1, isCurrentMonth: true, fullDate: '2026-10-01' },
    { day: 2, isCurrentMonth: true, fullDate: '2026-10-02' },
    { day: 3, isCurrentMonth: true, fullDate: '2026-10-03' },
    { day: 4, isCurrentMonth: true, fullDate: '2026-10-04' },
    { day: 5, isCurrentMonth: true, fullDate: '2026-10-05' },
    { day: 6, isCurrentMonth: true, fullDate: '2026-10-06' },
    { day: 7, isCurrentMonth: true, fullDate: '2026-10-07' },
    { day: 8, isCurrentMonth: true, fullDate: '2026-10-08' },
    { day: 9, isCurrentMonth: true, fullDate: '2026-10-09' },
    { day: 10, isCurrentMonth: true, fullDate: '2026-10-10' },
    { day: 11, isCurrentMonth: true, fullDate: '2026-10-11' },
    { day: 12, isCurrentMonth: true, fullDate: '2026-10-12' },
    { day: 13, isCurrentMonth: true, fullDate: '2026-10-13' },
    { day: 14, isCurrentMonth: true, fullDate: '2026-10-14' },
    { day: 15, isCurrentMonth: true, fullDate: '2026-10-15' },
    { day: 16, isCurrentMonth: true, fullDate: '2026-10-16' },
    { day: 17, isCurrentMonth: true, fullDate: '2026-10-17' },
    { day: 18, isCurrentMonth: true, fullDate: '2026-10-18' },
    { day: 19, isCurrentMonth: true, fullDate: '2026-10-19' },
    { day: 20, isCurrentMonth: true, fullDate: '2026-10-20' },
    { day: 21, isCurrentMonth: true, fullDate: '2026-10-21' },
    { day: 22, isCurrentMonth: true, fullDate: '2026-10-22' },
    { day: 23, isCurrentMonth: true, fullDate: '2026-10-23' },
    { day: 24, isCurrentMonth: true, fullDate: '2026-10-24' },
    { day: 25, isCurrentMonth: true, fullDate: '2026-10-25' },
    { day: 26, isCurrentMonth: true, fullDate: '2026-10-26' },
    { day: 27, isCurrentMonth: true, fullDate: '2026-10-27' },
    { day: 28, isCurrentMonth: true, fullDate: '2026-10-28' },
    { day: 29, isCurrentMonth: true, fullDate: '2026-10-29' },
    { day: 30, isCurrentMonth: true, fullDate: '2026-10-30' },
    { day: 31, isCurrentMonth: true, fullDate: '2026-10-31' },
    { day: 1, isCurrentMonth: false, fullDate: '2026-11-01' },
  ];

  const highlightedDates = ['2026-10-08', '2026-10-10', '2026-10-15', '2026-10-20', '2026-10-25'];

  return (
    <div className="bg-white rounded-2xl p-5 shadow-xs border border-slate-200 space-y-4 select-none">
      {/* Calendar Title & Nav */}
      <div className="flex items-center justify-between">
        <h3 className="font-extrabold text-sm text-slate-900">
          Follow-Up Calendar
        </h3>

        <div className="flex items-center gap-2">
          <button className="p-1 rounded-md text-slate-400 hover:text-slate-700">
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-xs font-bold text-slate-800">
            October 2026
          </span>
          <button className="p-1 rounded-md text-slate-400 hover:text-slate-700">
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Weekdays */}
      <div className="grid grid-cols-7 text-center text-[10px] font-extrabold text-slate-400">
        {daysOfWeek.map((day) => (
          <div key={day} className="py-1">
            {day}
          </div>
        ))}
      </div>

      {/* Date Grid Matrix */}
      <div className="grid grid-cols-7 text-center gap-1 text-xs font-bold">
        {calendarDays.map((item, idx) => {
          const isSelected = item.fullDate === selectedDate;
          const isHighlighted = highlightedDates.includes(item.fullDate);

          return (
            <button
              key={idx}
              onClick={() => onSelectDate(item.fullDate)}
              className={`h-8 rounded-full flex items-center justify-center relative transition-all ${
                !item.isCurrentMonth
                  ? 'text-slate-300'
                  : isSelected
                  ? 'bg-[#007b99] text-white shadow-xs'
                  : isHighlighted
                  ? 'text-cyan-700 bg-cyan-50 border border-cyan-200'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              <span>{item.day}</span>
              {isHighlighted && !isSelected && (
                <span className="w-1 h-1 rounded-full bg-cyan-600 absolute bottom-1"></span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
};
