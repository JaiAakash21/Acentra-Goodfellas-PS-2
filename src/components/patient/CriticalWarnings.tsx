'use client';

import React from 'react';
import { AlertTriangle, PhoneCall, HeartPulse, Droplets, Thermometer, Eye, Activity } from 'lucide-react';

export const CriticalWarnings: React.FC = () => {
  const symptoms = [
    {
      title: 'Chest tightness or breathlessness',
      icon: <HeartPulse className="w-5 h-5 text-rose-500 shrink-0" />,
    },
    {
      title: 'Active bleeding (at access site)',
      icon: <Droplets className="w-5 h-5 text-rose-500 shrink-0" />,
    },
    {
      title: 'High fever (> 100.4°F / 38°C)',
      icon: <Thermometer className="w-5 h-5 text-rose-500 shrink-0" />,
    },
    {
      title: 'Severe wound site redness',
      icon: <Eye className="w-5 h-5 text-rose-500 shrink-0" />,
    },
    {
      title: 'Persistent swelling or enlarging hematoma',
      icon: <Activity className="w-5 h-5 text-rose-500 shrink-0" />,
    },
  ];

  return (
    <div className="bg-[#fff1f2] rounded-2xl p-5 border border-rose-200 shadow-sm space-y-4 select-none">
      {/* Alert Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-rose-100 text-rose-600 flex items-center justify-center shrink-0 border border-rose-200">
            <AlertTriangle className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-extrabold text-sm text-slate-900 tracking-tight">
              Critical Warning Signs — Immediate Emergency Action
            </h3>
            <p className="text-xs text-rose-700 font-medium">
              If you experience any of the following symptoms noted in your discharge summary, seek immediate emergency care:
            </p>
          </div>
        </div>

        <a
          href="tel:108"
          className="bg-rose-600 hover:bg-rose-700 text-white font-extrabold text-xs px-4 py-2.5 rounded-full transition-all flex items-center gap-2 shadow-md shadow-rose-600/20"
        >
          <PhoneCall className="w-3.5 h-3.5" />
          <span>Emergency Line: 108 / 112</span>
        </a>
      </div>

      {/* 5 Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-2.5 pt-1">
        {symptoms.map((symp, idx) => (
          <div
            key={idx}
            className="bg-white/90 p-3 rounded-xl border border-rose-100 shadow-2xs flex items-center gap-2.5 hover:border-rose-300 transition-colors"
          >
            <div className="p-1.5 rounded-lg bg-rose-50 border border-rose-100">
              {symp.icon}
            </div>
            <span className="text-[11px] font-bold text-slate-800 leading-snug">
              {symp.title}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
