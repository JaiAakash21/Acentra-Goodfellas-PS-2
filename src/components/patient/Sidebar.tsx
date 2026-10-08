'use client';

import React from 'react';
import {
  LayoutDashboard,
  FileCheck,
  Clock,
  CheckSquare,
  Calendar,
  Pill,
  Stethoscope,
  Bot,
  ArrowRight,
  HeartPulse,
} from 'lucide-react';

interface SidebarProps {
  onOpenAssistant: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ onOpenAssistant }) => {
  const navItems = [
    { label: 'Dashboard', icon: <LayoutDashboard className="w-4 h-4" />, active: true },
    { label: 'My Care Plan', icon: <FileCheck className="w-4 h-4" /> },
    { label: 'Timeline', icon: <Clock className="w-4 h-4" /> },
    { label: 'Tasks', icon: <CheckSquare className="w-4 h-4" /> },
    { label: 'Calendar', icon: <Calendar className="w-4 h-4" /> },
    { label: 'Medications', icon: <Pill className="w-4 h-4" /> },
    { label: 'Tests & Appointments', icon: <Stethoscope className="w-4 h-4" /> },
    { label: 'Assistant', icon: <Bot className="w-4 h-4" />, badge: 'Coming Soon' },
  ];

  return (
    <aside className="w-64 bg-white text-slate-700 flex flex-col justify-between shrink-0 hidden lg:flex min-h-screen border-r border-slate-200 select-none">
      <div>
        {/* Brand Header */}
        <div className="p-5 border-b border-slate-100 flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-cyan-600 flex items-center justify-center text-white shadow-md shadow-cyan-600/20">
            <HeartPulse className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-extrabold text-slate-900 text-base tracking-tight leading-none">
              CareBridge
            </h1>
            <span className="text-[10px] font-medium text-slate-400">
              Your Discharge, Our Support.
            </span>
          </div>
        </div>

        {/* Navigation Section */}
        <nav className="p-3 space-y-1 text-xs font-semibold">
          {navItems.map((item, idx) => (
            <a
              key={idx}
              href={`#${item.label.toLowerCase().replace(/ /g, '-')}`}
              className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl transition-all ${
                item.active
                  ? 'bg-cyan-50 text-cyan-700 font-bold border border-cyan-200/60 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
              }`}
            >
              <div className="flex items-center gap-3">
                <span className={item.active ? 'text-cyan-700' : 'text-slate-400'}>
                  {item.icon}
                </span>
                <span>{item.label}</span>
              </div>

              {item.badge && (
                <span className="text-[9px] font-extrabold uppercase bg-purple-100 text-purple-700 px-2 py-0.5 rounded-md">
                  {item.badge}
                </span>
              )}
            </a>
          ))}
        </nav>
      </div>

      {/* Sidebar Footer / Assistant Promotion */}
      <div className="p-4 space-y-3">
        <div
          onClick={onOpenAssistant}
          className="bg-gradient-to-br from-blue-50 via-cyan-50 to-indigo-50 border border-cyan-200/80 rounded-2xl p-4 cursor-pointer hover:shadow-md transition-all space-y-2 group"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-cyan-600 text-white flex items-center justify-center shrink-0 shadow-md shadow-cyan-600/30">
              <Bot className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <div className="text-[11px] font-extrabold text-slate-900 leading-tight">
                Have a question?
              </div>
              <div className="text-[10px] text-cyan-700 font-bold flex items-center gap-1 group-hover:underline">
                <span>Ask your CarePlan Assistant</span>
                <ArrowRight className="w-3 h-3 shrink-0" />
              </div>
            </div>
          </div>
        </div>

        <div className="px-2 text-[10px] text-slate-400 font-mono text-center">
          CareBridge v1.0 (Hackathon Prototype)
        </div>
      </div>
    </aside>
  );
};
