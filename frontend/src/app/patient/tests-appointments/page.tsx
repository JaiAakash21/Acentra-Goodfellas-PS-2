'use client';

import React from 'react';
import { CalendarCheck2, ClipboardList, Stethoscope } from 'lucide-react';
import { usePatient } from '@/contexts/PatientContext';
import { useLanguage } from '@/locales/LanguageContext';

export default function TestsAppointmentsPage() {
  const { tasks, isLoading, error } = usePatient();
  const { t } = useLanguage();

  const appointments = tasks.filter((task) => task.type === 'APPOINTMENT');
  const tests = tasks.filter((task) => task.type === 'TEST');
  const completedItems = tasks.filter(
    (task) => (task.type === 'APPOINTMENT' || task.type === 'TEST') && task.status === 'COMPLETED'
  );

  if (isLoading) {
    return <div className="min-h-[60vh] flex items-center justify-center text-slate-500">Loading appointments and tests...</div>;
  }

  if (error) {
    return <div className="min-h-[60vh] flex items-center justify-center text-red-600">{error}</div>;
  }

  const renderCardList = (items: typeof tasks, emptyText: string) => {
    if (items.length === 0) {
      return <p className="text-sm text-slate-500">{emptyText}</p>;
    }

    return (
      <div className="space-y-3">
        {items.map((task) => (
          <div key={task.id} className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center justify-between gap-3">
              <div className="font-semibold text-slate-800">{task.title}</div>
              <span className="rounded-full bg-slate-100 px-2 py-1 text-[10px] font-bold uppercase text-slate-700">
                {task.status}
              </span>
            </div>
            <div className="mt-2 text-xs text-slate-600 space-y-1">
              {task.date && <div>{task.date}</div>}
              {task.time && <div>{task.time}</div>}
              {task.location && <div>{task.location}</div>}
              {task.doctorName && <div>{task.doctorName}</div>}
            </div>
            {task.sourceEvidence && (
              <div className="mt-3 text-[11px] text-slate-500 border-t border-slate-200 pt-2">
                {task.sourceEvidence.sourceDocument}
              </div>
            )}
          </div>
        ))}
      </div>
    );
  };

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <CalendarCheck2 className="w-6 h-6 text-cyan-600" />
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">{t.testsAppointmentsTitle}</h1>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <ClipboardList className="w-5 h-5 text-blue-600" />
            <h2 className="text-lg font-bold text-slate-900">Upcoming Appointments</h2>
          </div>
          {renderCardList(appointments, t.noUpcomingAppointments)}
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Stethoscope className="w-5 h-5 text-violet-600" />
            <h2 className="text-lg font-bold text-slate-900">Scheduled Tests</h2>
          </div>
          {renderCardList(tests, t.noScheduledTests)}
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <CalendarCheck2 className="w-5 h-5 text-emerald-600" />
            <h2 className="text-lg font-bold text-slate-900">Past / Completed</h2>
          </div>
          {renderCardList(completedItems, t.noPastItems)}
        </div>
      </div>
    </div>
  );
}
