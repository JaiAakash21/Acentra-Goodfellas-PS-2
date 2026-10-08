'use client';

import React from 'react';
import { HospitalCase } from '@/types/hospital';
import { FileText, UserCheck, ArrowRight } from 'lucide-react';

interface CasesViewProps {
  cases: HospitalCase[];
  onSelectCase: (caseId: string) => void;
}

export const CasesView: React.FC<CasesViewProps> = ({ cases, onSelectCase }) => {
  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5 select-none">
      <div className="flex items-center justify-between border-b border-slate-100 pb-4">
        <div>
          <h3 className="font-extrabold text-lg text-slate-900 tracking-tight">
            Hospital Cases Overview
          </h3>
          <p className="text-xs text-slate-500">
            Active synthetic inpatient and discharge coordinator cases
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 text-slate-400 font-extrabold uppercase text-[10px]">
              <th className="py-3 px-3">Patient</th>
              <th className="py-3 px-3">Case Type</th>
              <th className="py-3 px-3">Discharge Date</th>
              <th className="py-3 px-3">Status</th>
              <th className="py-3 px-3">Reviews</th>
              <th className="py-3 px-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
            {cases.map((c) => (
              <tr key={c.id} className="hover:bg-slate-50">
                <td className="py-3 px-3">
                  <div className="font-bold text-slate-900">{c.patientName}</div>
                  <div className="text-[10px] font-mono text-slate-400">{c.patientId}</div>
                </td>
                <td className="py-3 px-3 font-semibold text-slate-800">{c.caseType}</td>
                <td className="py-3 px-3 font-mono">{c.dischargeDate}</td>
                <td className="py-3 px-3">
                  <span className="text-[9px] font-extrabold uppercase bg-cyan-100 text-cyan-800 px-2 py-0.5 rounded">
                    {c.status}
                  </span>
                </td>
                <td className="py-3 px-3 font-mono text-slate-500">
                  {c.reviewItems.filter((r) => r.status === 'PENDING').length} Pending
                </td>
                <td className="py-3 px-3 text-right">
                  <button
                    onClick={() => onSelectCase(c.id)}
                    className="text-[11px] font-extrabold text-cyan-700 hover:text-cyan-800 bg-cyan-50 hover:bg-cyan-100 border border-cyan-200 px-3 py-1 rounded-lg flex items-center gap-1 ml-auto"
                  >
                    <span>View Plan</span>
                    <ArrowRight className="w-3 h-3" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
