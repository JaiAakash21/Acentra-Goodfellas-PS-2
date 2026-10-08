'use client';

import React from 'react';
import { AlertTriangle, PhoneCall, HeartPulse, Droplets, Thermometer, Crosshair, UserX } from 'lucide-react';
import { useLanguage } from '@/locales/LanguageContext';

export const CriticalWarnings: React.FC = () => {
  const { t } = useLanguage();

  const warningSigns = [
    {
      icon: HeartPulse,
      title: 'Chest tightness',
      subtitle: 'or breathlessness',
    },
    {
      icon: Droplets,
      title: 'Active bleeding',
      subtitle: '(at access site)',
    },
    {
      icon: Thermometer,
      title: 'High fever',
      subtitle: '(> 100.4°F / 38°C)',
    },
    {
      icon: Crosshair,
      title: 'Severe wound',
      subtitle: 'site redness',
    },
    {
      icon: UserX,
      title: 'Persistent swelling',
      subtitle: 'or enlarging hematoma',
    },
  ];

  return (
    <div className="w-full bg-[#fff1f2] border border-rose-200/80 rounded-2xl p-5 sm:p-6 shadow-sm">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-xl bg-rose-100 border border-rose-300 flex items-center justify-center text-rose-600 shrink-0">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-base sm:text-lg font-bold text-rose-900 tracking-tight">
              {t.criticalWarningsTitle}
            </h2>
            <p className="text-xs text-rose-700 font-medium mt-0.5">
              {t.criticalWarningsSubtitle}
            </p>
          </div>
        </div>

        {/* Emergency Phone Button */}
        <div className="shrink-0">
          <a
            href="tel:108"
            className="inline-flex items-center gap-2 bg-rose-600 hover:bg-rose-700 text-white font-bold text-xs sm:text-sm px-4 py-2.5 rounded-xl shadow-md shadow-rose-600/20 transition-all hover:scale-105"
          >
            <PhoneCall className="w-4 h-4 fill-white" />
            <span>{t.emergencyLine}</span>
          </a>
        </div>
      </div>

      {/* Grid of Warning Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 mt-4">
        {warningSigns.map((item, index) => {
          const Icon = item.icon;
          return (
            <div
              key={index}
              className="bg-white/90 backdrop-blur-sm border border-rose-100 rounded-xl p-3.5 flex items-center gap-3 shadow-sm hover:shadow transition-shadow"
            >
              <div className="w-9 h-9 rounded-lg bg-rose-50 flex items-center justify-center text-rose-500 shrink-0">
                <Icon className="w-5 h-5" />
              </div>
              <div className="leading-tight">
                <div className="text-xs font-bold text-slate-800">{item.title}</div>
                <div className="text-[11px] text-slate-500 font-medium">{item.subtitle}</div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
