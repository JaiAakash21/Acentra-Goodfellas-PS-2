'use client';

import React from 'react';
import Link from 'next/link';
import { Home, Calendar, Activity, Stethoscope, User, ArrowRight, CheckCircle2 } from 'lucide-react';
import { TimelineEvent } from '@/types/timeline';
import { useLanguage } from '@/locales/LanguageContext';

interface FollowUpTimelineProps {
  events: TimelineEvent[];
}

export const FollowUpTimeline: React.FC<FollowUpTimelineProps> = ({ events }) => {
  const { t } = useLanguage();

  const getIcon = (type: TimelineEvent['iconType']) => {
    switch (type) {
      case 'discharged':
        return Home;
      case 'wound':
        return Calendar;
      case 'test':
        return Activity;
      case 'cardiology':
        return Stethoscope;
      case 'physio':
        return User;
      default:
        return Calendar;
    }
  };

  return (
    <div className="w-full bg-white rounded-2xl border border-slate-200/80 p-6 shadow-sm">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-lg font-bold text-slate-900 tracking-tight">
            {t.followUpTimelineJourney}
          </h2>
          <p className="text-xs text-slate-500 font-medium">
            {t.chronologicalMilestones}
          </p>
        </div>
        <Link href="/patient/timeline" className="text-xs font-bold text-cyan-600 hover:text-cyan-700 inline-flex items-center gap-1 hover:underline">
          <span>{t.viewFullTimeline}</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* Timeline Steps */}
      <div className="relative py-4">
        {/* Background Connecting Bar */}
        <div className="absolute top-1/2 left-8 right-8 h-1 bg-slate-100 -translate-y-1/2 z-0 hidden sm:block"></div>

        <div className="grid grid-cols-2 sm:grid-cols-5 gap-4 relative z-10">
          {events.map((event, idx) => {
            const Icon = getIcon(event.iconType);
            const isCompleted = event.status === 'COMPLETED';
            const isDischarged = event.status === 'DISCHARGED';
            const isPending = event.status === 'PENDING';
            const isUnderReview = event.status === 'UNDER_REVIEW' || event.status === 'NEEDS_REVIEW';

            return (
              <div key={event.id} className="flex flex-col items-center text-center group">
                {/* Node Circle */}
                <div
                  className={`w-12 h-12 rounded-full flex items-center justify-center transition-transform group-hover:scale-110 shadow-sm ${
                    isDischarged
                      ? 'bg-slate-900 text-white ring-4 ring-slate-100'
                      : isCompleted
                      ? 'bg-emerald-500 text-white ring-4 ring-emerald-50'
                      : isUnderReview
                      ? 'bg-amber-500 text-white ring-4 ring-amber-50'
                      : 'bg-white border-2 border-cyan-500 text-cyan-600 ring-4 ring-cyan-50'
                  }`}
                >
                  {isCompleted ? (
                    <CheckCircle2 className="w-6 h-6 stroke-[2.5]" />
                  ) : (
                    <Icon className="w-5 h-5" />
                  )}
                </div>

<<<<<<< HEAD
                {/* Date and Time Label */}
                <div className="mt-3 flex flex-col items-center">
                  <div className="text-xs font-bold text-slate-800">
                    {(() => {
                      try {
                        const d = new Date(event.date);
                        if (isNaN(d.getTime())) return event.date;
                        return new Intl.DateTimeFormat('en-US', {
                          month: 'short',
                          day: 'numeric',
                          year: 'numeric'
                        }).format(d);
                      } catch (e) {
                        return event.date;
                      }
                    })()}
                  </div>
                  {event.date.includes('T') && (
                    <div className="text-[10px] font-semibold text-slate-500 mt-0.5">
                      {new Date(event.date).toLocaleTimeString('en-US', {
                        hour: 'numeric',
                        minute: '2-digit',
                        hour12: true
                      })}
                    </div>
                  )}
=======
                {/* Date Label */}
                <div className="mt-3 text-xs font-bold text-slate-800">
                  {event.date.split('-').slice(1).reverse().join(' ')}
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
                </div>

                {/* Event Title */}
                <div className="text-xs font-semibold text-slate-700 mt-0.5 line-clamp-1">
                  {event.title}
                </div>

                {/* Status Badge */}
                <div className="mt-1.5">
                  {isDischarged && (
                    <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wider">
                      {event.subtitle || 'Discharged'}
                    </span>
                  )}
                  {isCompleted && (
                    <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">
                      COMPLETED
                    </span>
                  )}
                  {isPending && (
                    <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-cyan-100 text-cyan-700">
                      PENDING
                    </span>
                  )}
                  {isUnderReview && (
                    <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-700">
                      UNDER REVIEW
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
