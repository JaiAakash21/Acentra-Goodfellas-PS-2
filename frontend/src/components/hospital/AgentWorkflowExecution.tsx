'use client';

import React from 'react';
import { CheckCircle2, Clock, AlertTriangle, Loader2, Bot } from 'lucide-react';
import { AgentWorkflowStep } from '@/types/hospital';

interface AgentWorkflowExecutionProps {
  steps: AgentWorkflowStep[];
  isPipelineRunning: boolean;
}

export const AgentWorkflowExecution: React.FC<AgentWorkflowExecutionProps> = ({
  steps,
  isPipelineRunning,
}) => {
  const getStepStatusBadge = (status: AgentWorkflowStep['status']) => {
    switch (status) {
      case 'COMPLETED':
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-emerald-800 bg-emerald-100 px-2.5 py-0.5 rounded-full">
            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
            <span>COMPLETED</span>
          </span>
        );
      case 'RUNNING':
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-cyan-800 bg-cyan-100 px-2.5 py-0.5 rounded-full animate-pulse">
            <Loader2 className="w-3 h-3 animate-spin text-cyan-600" />
            <span>RUNNING</span>
          </span>
        );
      case 'NEEDS_REVIEW':
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-amber-800 bg-amber-100 px-2.5 py-0.5 rounded-full">
            <AlertTriangle className="w-3 h-3 text-amber-600" />
            <span>NEEDS REVIEW</span>
          </span>
        );
      default:
        return (
          <span className="flex items-center gap-1 text-[10px] font-extrabold text-slate-500 bg-slate-100 px-2.5 py-0.5 rounded-full">
            <Clock className="w-3 h-3 text-slate-400" />
            <span>PENDING</span>
          </span>
        );
    }
  };

  return (
    <div className="bg-[#0b1e32] text-white rounded-2xl p-6 shadow-md border border-slate-800 space-y-5 select-none">
      {/* Panel Header */}
      <div className="flex items-center justify-between border-b border-slate-800 pb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-400/30 flex items-center justify-center text-cyan-400 shrink-0">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-extrabold text-base tracking-tight text-white">
              AGENT WORKFLOW EXECUTION
            </h3>
            <p className="text-xs text-slate-400 font-medium">
              Multi-agent extraction, validation, clinical safety verification & reviewer routing
            </p>
          </div>
        </div>

        {isPipelineRunning && (
          <div className="flex items-center gap-2 text-xs text-cyan-400 font-mono bg-[#14344e] px-3 py-1 rounded-full border border-cyan-500/30">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            <span>Multi-agent orchestration active</span>
          </div>
        )}
      </div>

      {/* 7 Step Pipeline List */}
      <div className="space-y-3">
        {steps.map((step, idx) => {
          const isCompleted = step.status === 'COMPLETED';
          const isRunning = step.status === 'RUNNING';
          const isNeedsReview = step.status === 'NEEDS_REVIEW';

          return (
            <div
              key={step.stepId}
              className={`p-3.5 rounded-xl border transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                isRunning
                  ? 'bg-[#153a54] border-cyan-400 shadow-md shadow-cyan-500/10'
                  : isNeedsReview
                  ? 'bg-amber-950/40 border-amber-500/50'
                  : isCompleted
                  ? 'bg-[#0e263c] border-slate-800'
                  : 'bg-slate-900/40 border-slate-800/60 opacity-60'
              }`}
            >
              <div className="flex items-start gap-3 min-w-0">
                <div
                  className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-black shrink-0 mt-0.5 ${
                    isCompleted
                      ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                      : isRunning
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 animate-pulse'
                      : isNeedsReview
                      ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                      : 'bg-slate-800 text-slate-500 border border-slate-700'
                  }`}
                >
                  {idx + 1}
                </div>

                <div className="space-y-0.5 min-w-0">
                  <div className="font-extrabold text-xs text-white leading-tight">
                    {step.name}
                  </div>
                  <div className="text-[11px] text-slate-400 leading-snug">
                    {step.description}
                  </div>
                  {step.detail && (
                    <div className="text-[10px] text-cyan-300/80 font-mono pt-0.5">
                      ↳ {step.detail}
                    </div>
                  )}
                </div>
              </div>

              <div className="shrink-0 self-end sm:self-auto">
                {getStepStatusBadge(step.status)}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
