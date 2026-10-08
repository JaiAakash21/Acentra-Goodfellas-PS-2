'use client';

import React, { useState } from 'react';
import { UploadCloud, FileCode2, Play, CheckCircle2, UserCheck, PlusCircle } from 'lucide-react';
import { HospitalCase } from '@/types/hospital';
import { hospitalService } from '@/services/hospitalService';

interface DischargeSummaryInputProps {
  selectedCase: HospitalCase;
<<<<<<< HEAD
  onRunPipeline: () => void;
=======
  onRunPipeline: (customSummaryText?: string) => void;
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  isPipelineRunning: boolean;
  onCaseCreated?: (newCase: HospitalCase) => void;
}

export const DischargeSummaryInput: React.FC<DischargeSummaryInputProps> = ({
  selectedCase,
  onRunPipeline,
  isPipelineRunning,
  onCaseCreated,
}) => {
  const [dragActive, setDragActive] = useState(false);
  const [summaryText, setSummaryText] = useState(selectedCase.rawSummaryText || '');
  const [patientName, setPatientName] = useState(selectedCase.patientName || 'Rajesh Kumar');
  const [isCreatingCase, setIsCreatingCase] = useState(false);

  React.useEffect(() => {
<<<<<<< HEAD
    setSummaryText(selectedCase.rawSummaryText || '');
    setPatientName(selectedCase.patientName || 'Rajesh Kumar');
=======
    if (selectedCase.rawSummaryText) {
      setSummaryText(selectedCase.rawSummaryText);
    }
    if (selectedCase.patientName) {
      setPatientName(selectedCase.patientName);
    }
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  }, [selectedCase]);

  const handleIngestNewSummary = async () => {
    if (!summaryText.trim()) return;
    setIsCreatingCase(true);
    const newCase = await hospitalService.createCaseFromSummary(summaryText, patientName);
    setIsCreatingCase(false);
    if (onCaseCreated) onCaseCreated(newCase);
<<<<<<< HEAD
    onRunPipeline();
=======
    onRunPipeline(summaryText);
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  };

  return (
    <div className="bg-white rounded-2xl p-6 shadow-sm border border-slate-200 space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div>
          <h3 className="font-extrabold text-base text-slate-900 tracking-tight">
            Discharge Summary Ingestion
          </h3>
          <p className="text-xs text-slate-500 font-medium">
            Upload synthetic discharge summary PDF or paste/edit custom clinical text
          </p>
        </div>

        <span className="bg-cyan-50 text-cyan-800 text-[10px] font-extrabold uppercase px-3 py-1 rounded-full border border-cyan-200">
          Live Gemini 1.5 & Firestore Sync
        </span>
      </div>

      {/* PDF Drag & Drop Area */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => { e.preventDefault(); setDragActive(false); }}
        className={`border-2 border-dashed rounded-2xl p-5 text-center transition-all flex flex-col items-center justify-center space-y-2 cursor-pointer ${
          dragActive
            ? 'border-cyan-500 bg-cyan-50/50'
            : 'border-slate-300 bg-slate-50/60 hover:bg-slate-50 hover:border-slate-400'
        }`}
      >
        <div className="w-12 h-12 rounded-2xl bg-cyan-100 text-cyan-700 flex items-center justify-center shadow-xs">
          <UploadCloud className="w-6 h-6" />
        </div>

        <div className="space-y-0.5">
          <div className="text-xs font-extrabold text-slate-800">
            {selectedCase.fileName || 'custom_discharge_summary.pdf'}
          </div>
          <p className="text-[11px] text-slate-500">
            Drag & drop PDF here, or type/edit clinical summary below
          </p>
        </div>

        <div className="flex items-center gap-2 text-[10px] font-mono text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-md border border-emerald-200">
          <CheckCircle2 className="w-3 h-3 text-emerald-600" />
          <span>Connected to Gemini 1.5 Flash AI Engine</span>
        </div>
      </div>

      {/* Patient Association */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-slate-50 p-3.5 rounded-xl border border-slate-200/80">
        <div className="flex items-center gap-2.5">
          <UserCheck className="w-4 h-4 text-slate-500" />
          <span className="text-xs font-bold text-slate-700">Patient Name:</span>
        </div>

        <input
          type="text"
          value={patientName}
          onChange={(e) => setPatientName(e.target.value)}
          className="bg-white px-3.5 py-1.5 rounded-lg border border-slate-300 text-xs font-extrabold text-slate-900 shadow-2xs focus:ring-2 focus:ring-cyan-500 outline-none"
          placeholder="Enter patient name..."
        />
      </div>

      {/* Raw Clinical Text / OCR Content Preview (Editable!) */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileCode2 className="w-4 h-4 text-slate-500" />
            <h4 className="text-xs font-extrabold text-slate-800">
              Raw Clinical Text / Discharge Summary Content
            </h4>
          </div>
          <span className="text-[10px] font-mono text-cyan-700 bg-cyan-50 px-2 py-0.5 rounded border border-cyan-200">
            Editable Input
          </span>
        </div>

        <textarea
          value={summaryText}
          onChange={(e) => setSummaryText(e.target.value)}
          placeholder="Paste or type discharge summary text here..."
          className="w-full bg-slate-950 text-slate-100 p-4 rounded-xl font-mono text-[11px] h-48 overflow-y-auto leading-relaxed border border-slate-800 shadow-inner resize-y focus:ring-2 focus:ring-cyan-400 outline-none"
        />
      </div>

      {/* Primary CTA Buttons */}
      <div className="pt-2 flex flex-col sm:flex-row gap-3">
        <button
          onClick={handleIngestNewSummary}
          disabled={isPipelineRunning || isCreatingCase}
          className="flex-1 bg-[#00d2eb] hover:bg-[#00be00] disabled:bg-slate-300 text-slate-950 font-black text-sm py-3.5 px-6 rounded-xl transition-all flex items-center justify-center gap-2.5 shadow-md shadow-cyan-500/20 active:scale-98"
        >
          <Play className="w-4 h-4 fill-slate-950 text-slate-950" />
          <span>
            {isPipelineRunning || isCreatingCase
              ? 'Executing Gemini 1.5 Pipeline...'
              : '▶ Ingest Summary & Run AI Pipeline'}
          </span>
        </button>
      </div>
    </div>
  );
};
