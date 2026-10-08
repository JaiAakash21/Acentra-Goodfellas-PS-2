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

  return (
    <header className="h-16 bg-white border-b border-slate-200/80 px-4 sm:px-8 flex items-center justify-end sticky top-0 z-30 select-none shadow-xs">
      <div className="flex items-center gap-4">
        {/* Language Selector */}
        <div className="flex items-center bg-slate-50 px-2 py-1 rounded-xl border border-slate-200 text-xs font-semibold text-slate-600">
          <Globe className="w-3.5 h-3.5 text-slate-400 mr-1.5" />
          {(['EN', 'TA', 'HI'] as Language[]).map((lang, idx) => (
            <React.Fragment key={lang}>
              {idx > 0 && <span className="text-slate-300 mx-1">/</span>}
              <button
                onClick={() => setLanguage(lang)}
                className={`transition-colors ${
                  language === lang
                    ? 'font-bold text-slate-900 underline underline-offset-2'
                    : 'hover:text-slate-900 text-slate-500'
                }`}
              >
                {lang === 'EN' ? 'EN' : lang === 'TA' ? 'தமிழ்' : 'हिन्दी'}
              </button>
            </React.Fragment>
          ))}
        </div>

        {/* Notifications Icon */}
        <button className="p-2 rounded-xl text-slate-500 hover:bg-slate-100 transition-colors relative">
          <Bell className="w-5 h-5 text-slate-600" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-500 border border-white"></span>
        </button>

        {/* Patient Profile Pill */}
        <div className="flex items-center gap-2.5 pl-3 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-blue-900 text-white flex items-center justify-center font-bold text-xs shadow-xs">
            {patient.name.charAt(0)}
          </div>
          <div className="hidden sm:block text-left">
            <div className="text-xs font-bold text-slate-900 leading-tight">
              {patient.name}
            </div>
            <div className="text-[10px] text-slate-400 font-medium">
              Patient
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
