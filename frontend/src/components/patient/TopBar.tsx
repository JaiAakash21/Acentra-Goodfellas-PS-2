'use client';

import React from 'react';
import { Bell, Globe } from 'lucide-react';
import { useLanguage, Language } from '@/locales/LanguageContext';
import { Patient } from '@/types/patient';

interface TopBarProps {
  patient: Patient;
}

export const TopBar: React.FC<TopBarProps> = ({ patient }) => {
  const { language, setLanguage } = useLanguage();

  const languages: { code: Language; label: string }[] = [
    { code: 'EN', label: 'EN' },
    { code: 'TA', label: 'தமிழ்' },
    { code: 'HI', label: 'हिन्दी' },
  ];

  return (
    <header className="w-full py-3 px-6 bg-white border-b border-slate-100 flex items-center justify-between sticky top-0 z-30">
      {/* Left side branding / title for mobile */}
      <div className="flex items-center gap-2 lg:hidden">
        <div className="w-8 h-8 rounded-lg bg-cyan-600 flex items-center justify-center text-white font-bold">
          CB
        </div>
        <span className="font-bold text-slate-800">CareBridge</span>
      </div>

      <div className="hidden lg:block text-xs text-slate-500 font-medium">
        Hospital Discharge & Follow-up Coordinator Portal
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-4 ml-auto">
        {/* Language Switcher */}
        <div className="flex items-center bg-slate-100 p-1 rounded-xl border border-slate-200/60">
          <Globe className="w-4 h-4 text-slate-400 ml-2 mr-1" />
          {languages.map((lang) => (
            <button
              key={lang.code}
              onClick={() => setLanguage(lang.code)}
              className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-all ${
                language === lang.code
                  ? 'bg-white text-cyan-700 shadow-sm'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              {lang.label}
            </button>
          ))}
        </div>

        {/* Notifications */}
        <button className="p-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-600 relative transition-colors">
          <Bell className="w-4 h-4" />
          <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full ring-2 ring-white"></span>
        </button>

        {/* User Pill */}
        <div className="flex items-center gap-2.5 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-cyan-700 text-white font-bold text-sm flex items-center justify-center shadow-sm ring-2 ring-cyan-100">
            {patient.name.charAt(0)}
          </div>
          <div className="hidden sm:block text-left leading-tight">
            <div className="text-xs font-bold text-slate-800">{patient.name}</div>
            <div className="text-[10px] text-slate-500 font-medium">Patient</div>
          </div>
        </div>
      </div>
    </header>
  );
};
