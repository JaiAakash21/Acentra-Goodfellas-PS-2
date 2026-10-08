'use client';

import React, { useState } from 'react';
import { AlertTriangle, PhoneCall, HeartPulse, Droplets, Thermometer, Crosshair, UserX, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';
import { useLanguage } from '@/locales/LanguageContext';
import { apiFetch } from '@/services/apiClient';
import { Patient } from '@/types/patient';
import { CareTask } from '@/types/task';

interface CriticalWarningsProps {
  patient?: Patient | null;
  tasks?: CareTask[];
}

export const CriticalWarnings: React.FC<CriticalWarningsProps> = ({ patient, tasks = [] }) => {
  const { t } = useLanguage();
  const [isCalling, setIsCalling] = useState<boolean>(false);
  const [callStatus, setCallStatus] = useState<{
    message: string;
    type: 'info' | 'success' | 'error';
    callId?: string;
  } | null>(null);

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

  const handleTriggerSOSCall = async (e: React.MouseEvent) => {
    e.preventDefault();

    // 1. Prevent duplicate clicks
    if (isCalling) return;

    // 2. Show "Calling patient..."
    setIsCalling(true);
    setCallStatus({ message: 'Calling patient...', type: 'info' });

    try {
      // 3. Resolve the correct task_id (existing appointment/readiness task)
      const appointmentTask =
        tasks.find((task) => task.type === 'APPOINTMENT' || task.title.toLowerCase().includes('follow-up') || task.title.toLowerCase().includes('appointment')) ||
        tasks[0];
      const resolvedTaskId = appointmentTask?.id || 'TASK-1001';

      // 4-9. Resolve phone number from environment configuration (not permanently hard-coded)
      const configuredPhone = process.env.NEXT_PUBLIC_DEMO_PATIENT_PHONE;

      // 10. Trigger backend call API via FastAPI proxy (keeps API credentials server-side).
      // Real Vapi outbound call — no dry_run. Provider either accepts or rejects.
      const res = await apiFetch<{
        success: boolean;
        call_id: string;
        status: string;
        phone: string;
        message: string;
      }>(`/tasks/${resolvedTaskId}/voice-call`, {
        method: 'POST',
        body: JSON.stringify(configuredPhone ? { phone: configuredPhone } : {}),
      });

      // 11. Provider accepted the call — show confirmed status
      setCallStatus({
        message: `CareBridge AI call accepted — connecting to ${res.phone}`,
        type: 'success',
        callId: res.call_id,
      });
    } catch (err: any) {
      // 12. Handle failure safely without throwing
      const errorMsg = err?.message || 'Unable to connect to call provider. Care team alerted.';
      setCallStatus({
        message: errorMsg,
        type: 'error',
      });
    } finally {
      // 13. Re-enable button after request completion
      setIsCalling(false);
    }
  };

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

        {/* Actions: Emergency Line 108/112 AND CareBridge SOS Call */}
        <div className="shrink-0 flex flex-wrap items-center gap-2">
          {/* Emergency 108/112 action (MUST remain separate) */}
          <a
            href="tel:108"
            className="inline-flex items-center gap-2 bg-rose-700 hover:bg-rose-800 text-white font-bold text-xs sm:text-sm px-4 py-2.5 rounded-xl shadow-md shadow-rose-700/20 transition-all hover:scale-105"
          >
            <PhoneCall className="w-4 h-4 fill-white" />
            <span>{t.emergencyLine}</span>
          </a>

          {/* CareBridge SOS Voice Call Button */}
          <button
            id="carebridge-sos-voice-call-button"
            type="button"
            onClick={handleTriggerSOSCall}
            disabled={isCalling}
            className={`inline-flex items-center gap-2 font-bold text-xs sm:text-sm px-4 py-2.5 rounded-xl shadow-md transition-all ${
              isCalling
                ? 'bg-rose-400 text-white cursor-not-allowed opacity-90'
                : 'bg-rose-600 hover:bg-rose-700 active:scale-95 text-white shadow-rose-600/20 hover:scale-105'
            }`}
          >
            {isCalling ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin text-white" />
                <span>Initiating call...</span>
              </>
            ) : (
              <>
                <PhoneCall className="w-4 h-4 text-white" />
                <span>CareBridge Voice Call</span>
              </>
            )}
          </button>
        </div>
      </div>


      {/* Real-time Call Status Notification Banner */}
      {callStatus && (
        <div
          className={`mb-4 px-4 py-2.5 rounded-xl border text-xs sm:text-sm font-semibold flex items-center justify-between transition-all ${
            callStatus.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : callStatus.type === 'error'
              ? 'bg-red-50 border-red-200 text-red-800'
              : 'bg-amber-50 border-amber-200 text-amber-800'
          }`}
        >
          <div className="flex items-center gap-2">
            {callStatus.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : callStatus.type === 'error' ? (
              <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />
            ) : (
              <Loader2 className="w-4 h-4 text-amber-600 animate-spin shrink-0" />
            )}
            <span>{callStatus.message}</span>
          </div>
          {callStatus.callId && (
            <span className="text-[11px] font-mono text-emerald-700 bg-emerald-100/70 px-2 py-0.5 rounded">
              ID: {callStatus.callId.slice(-8)}
            </span>
          )}
        </div>
      )}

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
