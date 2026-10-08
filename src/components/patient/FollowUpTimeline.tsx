'use client';

import React from 'react';
import { Home, CheckCircle2, Calendar, User, ArrowRight } from 'lucide-react';
import { TimelineEvent } from '@/types/timeline';

interface FollowUpTimelineProps {
  events?: TimelineEvent[];
}

export const FollowUpTimeline: React.FC<FollowUpTimelineProps> = () => {
  const steps = [
    {
      date: '8 Oct',
      title: 'Discharged',
      subtitle: 'Metro Apex Hospital',
      icon: <Home className="w-4 h-4 text-slate-700" />,
      circleBg: 'bg-slate-100 border-slate-300',
      completed: true,
    },
    {
      date: '10 Oct',
      title: 'Wound Dressing',
      badge: 'COMPLETED',
      badgeClass: 'bg-emerald-100 text-emerald-800',
      icon: <CheckCircle2 className="w-4 h-4 text-white" />,
      circleBg: 'bg-emerald-600 border-emerald-600',
      completed: true,
    },
    {
      date: '15 Oct',
      title: 'CBC Blood Test',
      badge: 'COMPLETED',
      badgeClass: 'bg-emerald-100 text-emerald-800',
      icon: <CheckCircle2 className="w-4 h-4 text-white" />,
      circleBg: 'bg-emerald-600 border-emerald-600',
      completed: true,
    },
    {
      date: '20 Oct',
      title: 'Cardiology Follow-up',
      badge: 'PENDING',
      badgeClass: 'bg-cyan-100 text-cyan-800',
      icon: <Calendar className="w-4 h-4 text-cyan-700" />,
      circleBg: 'bg-cyan-50 border-cyan-300',
      completed: false,
    },
    {
      date: '25 Oct',
      title: 'Physiotherapy',
      badge: 'PENDING',
      badgeClass: 'bg-cyan-100 text-cyan-800',
      icon: <User className="w-4 h-4 text-cyan-700" />,
      circleBg: 'bg-cyan-50 border-cyan-300',
      completed: false,
    },
  ];

  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-6 select-none">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
            Follow-Up Timeline Journey
          </h3>
          <p className="text-xs text-slate-500 font-medium">
            Chronological clinical milestones after discharge
          </p>
        </div>

        <a
          href="#timeline"
          className="text-xs font-bold text-cyan-700 hover:text-cyan-800 flex items-center gap-1 hover:underline"
        >
          <span>View Full Timeline</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </a>
      </div>

      {/* Stepper Track */}
      <div className="relative pt-2 pb-2">
        {/* Horizontal Connector Line */}
        <div className="absolute top-[34px] left-[10%] right-[10%] h-0.5 bg-slate-200 z-0 hidden md:block"></div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-6 relative z-10 text-center">
          {steps.map((step, idx) => (
            <div key={idx} className="flex flex-col items-center space-y-2">
              <span className="text-xs font-bold text-slate-800">
                {step.date}
              </span>

              <div
                className={`w-10 h-10 rounded-full border-2 flex items-center justify-center shadow-xs transition-transform hover:scale-110 ${step.circleBg}`}
              >
                {step.icon}
              </div>

              <div className="space-y-0.5">
                <div className="text-xs font-bold text-slate-900 leading-tight">
                  {step.title}
                </div>
                {step.subtitle && (
                  <div className="text-[10px] text-slate-400">
                    {step.subtitle}
                  </div>
                )}
                {step.badge && (
                  <span
                    className={`inline-block text-[9px] font-extrabold uppercase px-2 py-0.5 rounded-md mt-1 ${step.badgeClass}`}
                  >
                    {step.badge}
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
