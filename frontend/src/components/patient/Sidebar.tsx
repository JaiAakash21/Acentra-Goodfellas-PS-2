'use client';

import React from 'react';
import { 
  LayoutDashboard, 
  ClipboardList, 
  Clock, 
  CheckSquare, 
  Calendar as CalendarIcon, 
  Pill, 
  Stethoscope, 
  Bot, 
  Heart,
  MessageSquare
} from 'lucide-react';
import { useLanguage } from '@/locales/LanguageContext';

interface SidebarProps {
  onOpenAssistant: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ onOpenAssistant }) => {
  const { t } = useLanguage();

  const navItems = [
    { label: t.dashboard, icon: LayoutDashboard, active: true },
    { label: t.myCarePlan, icon: ClipboardList, active: false },
    { label: t.timeline, icon: Clock, active: false },
    { label: t.tasks, icon: CheckSquare, active: false },
    { label: t.calendar, icon: CalendarIcon, active: false },
    { label: t.medications, icon: Pill, active: false },
    { label: t.testsAndAppointments, icon: Stethoscope, active: false },
    { label: t.assistant, icon: Bot, active: false, badge: t.comingSoon },
  ];

  return (
    <aside className="w-64 bg-slate-50 border-r border-slate-200 flex flex-col justify-between h-screen sticky top-0 hidden lg:flex select-none">
      <div>
        {/* Brand Header */}
        <div className="p-6 border-b border-slate-100 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-600 to-teal-400 flex items-center justify-center text-white shadow-md shadow-cyan-500/20">
            <Heart className="w-6 h-6 fill-white stroke-none" />
          </div>
          <div>
            <h1 className="font-bold text-xl text-slate-800 tracking-tight leading-none">
              {t.brand}
            </h1>
            <p className="text-xs text-slate-500 font-medium mt-1">
              {t.tagline}
            </p>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="p-4 space-y-1">
          {navItems.map((item, idx) => {
            const Icon = item.icon;
            return (
              <button
                key={idx}
                className={`w-full flex items-center justify-between px-4 py-3 rounded-xl font-medium text-sm transition-all duration-150 ${
                  item.active
                    ? 'bg-cyan-50 text-cyan-700 shadow-sm border border-cyan-100/80 font-semibold'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-5 h-5 ${item.active ? 'text-cyan-600' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </div>
                {item.badge && (
                  <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full bg-purple-100 text-purple-700 font-bold">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom Assistant Promo Card */}
      <div className="p-4 space-y-3">
        <div className="bg-gradient-to-br from-cyan-500/10 via-teal-500/5 to-slate-100 border border-cyan-200/60 rounded-2xl p-4 text-center relative overflow-hidden group">
          <div className="w-12 h-12 mx-auto rounded-full bg-white shadow-md flex items-center justify-center text-cyan-600 mb-2 group-hover:scale-110 transition-transform">
            <Bot className="w-7 h-7" />
          </div>
          <p className="text-xs font-semibold text-slate-800">
            {t.haveQuestion}
          </p>
          <button 
            onClick={onOpenAssistant}
            className="mt-2 text-xs font-bold text-cyan-700 hover:text-cyan-800 inline-flex items-center gap-1 group-hover:underline"
          >
            <span>{t.askCarePlanAssistant}</span>
            <span>→</span>
          </button>
        </div>

        <div className="px-2 text-center">
          <p className="text-[11px] text-slate-400 font-medium">
            CareBridge v1.0 (Hackathon Prototype)
          </p>
        </div>
      </div>
    </aside>
  );
};
