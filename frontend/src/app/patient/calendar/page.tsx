'use client';

import React, { useMemo, useState } from 'react';
import { CalendarDays } from 'lucide-react';
import { usePatient } from '@/contexts/PatientContext';
import { MiniCalendar } from '@/components/patient/MiniCalendar';
import { TasksForDate } from '@/components/patient/TasksForDate';
import { useLanguage } from '@/locales/LanguageContext';

export default function CalendarPage() {
  const { tasks, patient, isLoading, error } = usePatient();
  const { t } = useLanguage();
  const initialDate = patient?.dischargeDate || tasks[0]?.date || '2026-10-08';
  const [selectedDate, setSelectedDate] = useState<string>(initialDate);

  const dateSummary = useMemo(() => {
    const items = tasks.filter((task) => task.date === selectedDate);
    return {
      items,
      upcoming: tasks.filter((task) => task.date && task.date >= selectedDate).slice(0, 4),
    };
  }, [selectedDate, tasks]);

  if (isLoading) {
    return <div className="min-h-[60vh] flex items-center justify-center text-slate-500">Loading calendar...</div>;
  }

  if (error || !patient) {
    return <div className="min-h-[60vh] flex items-center justify-center text-red-600">{error || 'Unable to load calendar.'}</div>;
  }

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <CalendarDays className="w-6 h-6 text-cyan-600" />
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">{t.calendarTitle}</h1>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[1.1fr_0.9fr] gap-6">
        <MiniCalendar selectedDate={selectedDate} onSelectDate={setSelectedDate} tasks={tasks} />

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <h2 className="text-lg font-bold text-slate-900 mb-4">Overview for {selectedDate}</h2>
          {dateSummary.items.length === 0 ? (
            <p className="text-sm text-slate-500">No follow-up tasks or appointments for this date.</p>
          ) : (
            <ul className="space-y-2">
              {dateSummary.items.map((task) => (
                <li key={task.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div className="font-semibold text-slate-800">{task.title}</div>
                  <div className="mt-1 text-xs text-slate-500">{task.status} • {task.time || 'All day'}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <TasksForDate selectedDate={selectedDate} tasks={tasks} />

      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900 mb-4">Important upcoming dates</h2>
        {dateSummary.upcoming.length === 0 ? (
          <p className="text-sm text-slate-500">No upcoming verified dates available.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {dateSummary.upcoming.map((task) => (
              <div key={task.id} className="rounded-xl border border-cyan-200 bg-cyan-50 p-3">
                <div className="text-xs font-bold uppercase tracking-wide text-cyan-700">{task.type}</div>
                <div className="mt-2 font-semibold text-slate-800">{task.title}</div>
                <div className="mt-1 text-xs text-slate-600">{task.date}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
