'use client';

import React, { useMemo } from 'react';
import { Clock3, CalendarCheck2, Stethoscope } from 'lucide-react';
import { usePatient } from '@/contexts/PatientContext';
import { FollowUpTimeline } from '@/components/patient/FollowUpTimeline';
import { useLanguage } from '@/locales/LanguageContext';
import { TimelineEvent } from '@/types/timeline';

const getEventIcon = (taskType: string) => {
  if (taskType === 'APPOINTMENT') return 'cardiology';
  if (taskType === 'TEST') return 'test';
  if (taskType === 'MEDICATION') return 'wound';
  if (taskType === 'PHYSIOTHERAPY') return 'physio';
  return 'wound';
};

export default function TimelinePage() {
  const { patient, tasks, isLoading, error } = usePatient();
  const { t } = useLanguage();

  const timelineEvents = useMemo<TimelineEvent[]>(() => {
    if (!patient) return [];

    const dischargeEvent: TimelineEvent = {
      id: 'discharge',
      date: patient.dischargeDate,
      title: 'Discharged',
      subtitle: patient.hospital,
      status: 'DISCHARGED',
      location: patient.hospital,
      iconType: 'discharged',
    };

    const taskEvents = tasks
      .filter((task) => task.date)
      .map((task) => ({
        id: task.id,
        date: task.date as string,
        title: task.title,
        subtitle: task.status,
        status: task.status === 'NEEDS_REVIEW' ? 'UNDER_REVIEW' : task.status,
        location: task.location || 'Care plan',
        iconType: getEventIcon(task.type),
      }))
      .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

    return [dischargeEvent, ...taskEvents].sort(
      (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()
    );
  }, [patient, tasks]);

  if (isLoading) {
    return <div className="min-h-[60vh] flex items-center justify-center text-slate-500">Loading timeline...</div>;
  }

  if (error || !patient) {
    return <div className="min-h-[60vh] flex items-center justify-center text-red-600">{error || 'Unable to load timeline.'}</div>;
  }

  const completedEvents = timelineEvents.filter((event) => event.status === 'COMPLETED');
  const pendingEvents = timelineEvents.filter((event) => event.status === 'PENDING');
  const reviewEvents = timelineEvents.filter((event) => event.status === 'UNDER_REVIEW' || event.status === 'NEEDS_REVIEW');

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <Clock3 className="w-6 h-6 text-cyan-600" />
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">{t.timelineTitle}</h1>
        </div>
      </div>

      <FollowUpTimeline events={timelineEvents} />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <CalendarCheck2 className="w-5 h-5 text-emerald-600" />
            <h2 className="text-lg font-bold text-slate-900">Completed</h2>
          </div>
<<<<<<< HEAD
          {completedEvents.length === 0 ? <p className="text-sm text-slate-500">No completed follow-up events yet.</p> : <ul className="space-y-2">{completedEvents.map((event) => <li key={event.id} className="rounded-xl bg-emerald-50 border border-emerald-100 p-3 text-sm text-slate-700 font-semibold">{event.title} <span className="block text-xs text-emerald-600/80 font-normal mt-1">{new Date(event.date).toLocaleDateString()}</span></li>)}</ul>}
=======
          {completedEvents.length === 0 ? <p className="text-sm text-slate-500">No completed follow-up events yet.</p> : <ul className="space-y-2">{completedEvents.map((event) => <li key={event.id} className="rounded-xl bg-emerald-50 border border-emerald-100 p-3 text-sm text-slate-700">{event.title}</li>)}</ul>}
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Clock3 className="w-5 h-5 text-cyan-600" />
            <h2 className="text-lg font-bold text-slate-900">Pending</h2>
          </div>
<<<<<<< HEAD
          {pendingEvents.length === 0 ? <p className="text-sm text-slate-500">{t.noFollowUpTasks}</p> : <ul className="space-y-2">{pendingEvents.map((event) => <li key={event.id} className="rounded-xl bg-cyan-50 border border-cyan-100 p-3 text-sm text-slate-700 font-semibold">{event.title} <span className="block text-xs text-cyan-600/80 font-normal mt-1">{new Date(event.date).toLocaleDateString()}</span></li>)}</ul>}
=======
          {pendingEvents.length === 0 ? <p className="text-sm text-slate-500">{t.noFollowUpTasks}</p> : <ul className="space-y-2">{pendingEvents.map((event) => <li key={event.id} className="rounded-xl bg-cyan-50 border border-cyan-100 p-3 text-sm text-slate-700">{event.title}</li>)}</ul>}
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Stethoscope className="w-5 h-5 text-amber-600" />
            <h2 className="text-lg font-bold text-slate-900">Under Review</h2>
          </div>
<<<<<<< HEAD
          {reviewEvents.length === 0 ? <p className="text-sm text-slate-500">No items are currently under review.</p> : <ul className="space-y-2">{reviewEvents.map((event) => <li key={event.id} className="rounded-xl bg-amber-50 border border-amber-100 p-3 text-sm text-slate-700 font-semibold">{event.title} <span className="block text-xs text-amber-600/80 font-normal mt-1">{new Date(event.date).toLocaleDateString()}</span></li>)}</ul>}
=======
          {reviewEvents.length === 0 ? <p className="text-sm text-slate-500">No items are currently under review.</p> : <ul className="space-y-2">{reviewEvents.map((event) => <li key={event.id} className="rounded-xl bg-amber-50 border border-amber-100 p-3 text-sm text-slate-700">{event.title}</li>)}</ul>}
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
        </div>
      </div>
    </div>
  );
}
