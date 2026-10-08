'use client';

import React from 'react';
import { Building2, ShieldCheck, UserCheck, Activity, FileText, CheckCircle2, Bell } from 'lucide-react';

export type HospitalTab = 'dashboard' | 'cases' | 'review-queue' | 'activity';

interface HospitalHeaderProps {
  activeTab: HospitalTab;
  onTabChange: (tab: HospitalTab) => void;
  pendingReviewCount: number;
}

export const HospitalHeader: React.FC<HospitalHeaderProps> = ({
  activeTab,
  onTabChange,
  pendingReviewCount,
}) => {
  const tabs = [
    { id: 'dashboard' as const, label: 'Dashboard', icon: <Activity className="w-4 h-4" /> },
    { id: 'cases' as const, label: 'Cases', icon: <FileText className="w-4 h-4" /> },
    {
      id: 'review-queue' as const,
      label: 'Review Queue',
      icon: <ShieldCheck className="w-4 h-4" />,
      badge: pendingReviewCount > 0 ? pendingReviewCount : undefined,
    },
    { id: 'activity' as const, label: 'Activity & Audit', icon: <CheckCircle2 className="w-4 h-4" /> },
  ];

  return (
    <header className="bg-[#0b1e32] text-white border-b border-slate-800 shadow-md select-none sticky top-0 z-30">
      {/* Top Hospital Title Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-8 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-400/30 flex items-center justify-center text-cyan-400 shrink-0 shadow-xs">
            <Building2 className="w-6 h-6" />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-extrabold uppercase bg-cyan-900/60 text-cyan-300 px-2 py-0.5 rounded border border-cyan-500/30 tracking-wider">
                HOSPITAL AUTHORITY PORTAL
              </span>
              <span className="text-xs text-slate-400 font-mono hidden sm:inline">
                Metro Apex Multispeciality Hospital
              </span>
            </div>

            <h1 className="text-lg sm:text-xl font-black tracking-tight text-white mt-0.5">
              Discharge Summary Ingestion & Plan Generator
            </h1>
          </div>
        </div>

        {/* User Profile Right */}
        <div className="flex items-center gap-4 shrink-0">
          <div className="hidden sm:flex items-center gap-2.5 bg-[#122e49] px-3.5 py-1.5 rounded-xl border border-slate-700/60">
            <UserCheck className="w-4 h-4 text-cyan-400" />
            <div className="text-left text-xs">
              <div className="font-extrabold text-white leading-tight">
                Dr. A. Sharma
              </div>
              <div className="text-[10px] text-cyan-300 font-medium">
                Care Coordinator / Authority
              </div>
            </div>
          </div>

          <button className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors relative">
            <Bell className="w-5 h-5" />
            {pendingReviewCount > 0 && (
              <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-500 border border-slate-900"></span>
            )}
          </button>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="max-w-7xl mx-auto px-4 sm:px-8 border-t border-slate-800/80 flex items-center gap-1 overflow-x-auto no-scrollbar">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-extrabold transition-all border-b-2 whitespace-nowrap ${
                isActive
                  ? 'border-cyan-400 text-cyan-300 bg-slate-800/40'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-800/20'
              }`}
            >
              {tab.icon}
              <span>{tab.label}</span>
              {tab.badge !== undefined && (
                <span className="text-[9px] font-black bg-rose-500 text-white px-1.5 py-0.2 rounded-full">
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </header>
  );
};
