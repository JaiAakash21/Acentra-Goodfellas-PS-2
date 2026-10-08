'use client';

import React, { useMemo, useState } from 'react';
import { AlertTriangle, CalendarClock, CheckCircle2, ClipboardList, FileText, Pill, ShieldAlert, Stethoscope } from 'lucide-react';
import { usePatient } from '@/contexts/PatientContext';
import { CarePlanProgress } from '@/components/patient/CarePlanProgress';
import { EvidenceDrawer } from '@/components/patient/EvidenceDrawer';
import { TaskCard } from '@/components/patient/TaskCard';
import { useLanguage } from '@/locales/LanguageContext';

export default function CarePlanPage() {
  const { patient, tasks, isLoading, error, updateTaskStatus } = usePatient();
  const { t } = useLanguage();
  const [evidenceTaskId, setEvidenceTaskId] = useState<string | null>(null);

  const activeTasks = useMemo(
    () => tasks.filter((task) => task.status === 'PENDING' || task.status === 'IN_PROGRESS'),
    [tasks]
  );
  const completedTasks = useMemo(() => tasks.filter((task) => task.status === 'COMPLETED'), [tasks]);
  const pendingTasks = useMemo(() => tasks.filter((task) => task.status === 'PENDING'), [tasks]);
  const underReviewTasks = useMemo(() => tasks.filter((task) => task.status === 'NEEDS_REVIEW'), [tasks]);
  const appointmentTasks = useMemo(() => tasks.filter((task) => task.type === 'APPOINTMENT'), [tasks]);
  const testTasks = useMemo(() => tasks.filter((task) => task.type === 'TEST'), [tasks]);
  const medicationTasks = useMemo(() => tasks.filter((task) => task.type === 'MEDICATION'), [tasks]);
  const warningTasks = useMemo(() => tasks.filter((task) => task.type === 'WARNING_SIGN'), [tasks]);
  const careInstructions = useMemo(
    () => tasks.filter((task) => !['APPOINTMENT', 'TEST', 'MEDICATION'].includes(task.type as string)),
    [tasks]
  );

  const totalCount = Math.max(tasks.length, 1);
  const completedCount = completedTasks.length;
  const underReviewCount = underReviewTasks.length;
  const pendingCount = pendingTasks.length;
  const progressPercentage = Math.round((completedCount / totalCount) * 100);
  const selectedEvidenceTask = tasks.find((task) => task.id === evidenceTaskId) || null;

  const handleToggleTaskStatus = async (taskId: string) => {
    const targetTask = tasks.find((task) => task.id === taskId);
    if (!targetTask) return;
    const nextStatus = targetTask.status === 'COMPLETED' ? 'PENDING' : 'COMPLETED';
    await updateTaskStatus(taskId, nextStatus);
  };

  if (isLoading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center bg-slate-100 text-slate-500">
        Loading care plan...
      </div>
    );
  }

  if (error || !patient) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center bg-slate-100 text-red-600 px-4 text-center">
        {error || 'Unable to load patient care plan.'}
      </div>
    );
  }

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-cyan-700">{t.patientOverview}</p>
            <h1 className="mt-2 text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">
              {t.carePlanTitle}
            </h1>
          </div>
          <div className="text-sm text-slate-500 font-medium">
            {patient.name} • {patient.diagnosis}
          </div>
        </div>
      </div>

      <CarePlanProgress
        completedCount={completedCount}
        totalCount={totalCount}
        pendingCount={pendingCount}
        underReviewCount={underReviewCount}
        percentage={progressPercentage}
      />

      <div className="grid grid-cols-1 xl:grid-cols-[1.7fr_1fr] gap-6">
        <div className="space-y-6">
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <ClipboardList className="w-5 h-5 text-cyan-600" />
              <h2 className="text-lg font-bold text-slate-900">{t.activeTasks}</h2>
            </div>
            {activeTasks.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-200 bg-slate-50 p-6 text-sm text-slate-500">
                {t.noFollowUpTasks}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {activeTasks.map((task) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    onOpenEvidence={(id) => setEvidenceTaskId(id)}
                    onOpenProvider={() => undefined}
                    onToggleStatus={handleToggleTaskStatus}
                  />
                ))}
              </div>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <CheckCircle2 className="w-5 h-5 text-emerald-600" />
              <h2 className="text-lg font-bold text-slate-900">{t.completedTasks}</h2>
            </div>
            {completedTasks.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-slate-200 bg-slate-50 p-6 text-sm text-slate-500">
                {t.noPastItems}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {completedTasks.slice(0, 4).map((task) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    onOpenEvidence={(id) => setEvidenceTaskId(id)}
                    onOpenProvider={() => undefined}
                    onToggleStatus={handleToggleTaskStatus}
                  />
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="space-y-6">
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <CalendarClock className="w-5 h-5 text-blue-600" />
              <h2 className="text-lg font-bold text-slate-900">{t.upcomingAppointments}</h2>
            </div>
            {appointmentTasks.length === 0 ? (
              <p className="text-sm text-slate-500">{t.noUpcomingAppointments}</p>
            ) : (
              <ul className="space-y-3">
                {appointmentTasks.map((task) => (
                  <li key={task.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="font-semibold text-slate-800">{task.title}</div>
                    <div className="mt-1 text-xs text-slate-500">{task.date} • {task.time}</div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <Stethoscope className="w-5 h-5 text-violet-600" />
              <h2 className="text-lg font-bold text-slate-900">{t.scheduledTests}</h2>
            </div>
            {testTasks.length === 0 ? (
              <p className="text-sm text-slate-500">{t.noScheduledTests}</p>
            ) : (
              <ul className="space-y-3">
                {testTasks.map((task) => (
                  <li key={task.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="font-semibold text-slate-800">{task.title}</div>
                    <div className="mt-1 text-xs text-slate-500">{task.date} • {task.status}</div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <Pill className="w-5 h-5 text-orange-600" />
              <h2 className="text-lg font-bold text-slate-900">{t.medicationsTitle}</h2>
            </div>
            {medicationTasks.length === 0 ? (
              <p className="text-sm text-slate-500">{t.noMedicationsRecorded}</p>
            ) : (
              <ul className="space-y-3">
                {medicationTasks.map((task) => (
                  <li key={task.id} className="rounded-xl border border-slate-200 bg-orange-50 p-3">
                    <div className="font-semibold text-slate-800">{task.title}</div>
                    {task.frequency && <div className="text-xs text-slate-600 mt-1">{task.frequency}</div>}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-3 mb-4">
            <FileText className="w-5 h-5 text-cyan-600" />
            <h2 className="text-lg font-bold text-slate-900">{t.careInstructions}</h2>
          </div>
          {careInstructions.length === 0 ? (
            <p className="text-sm text-slate-500">No verified care instructions recorded.</p>
          ) : (
            <ul className="space-y-3">
              {careInstructions.map((task) => (
                <li key={task.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <div className="font-semibold text-slate-800">{task.title}</div>
                  <div className="text-xs text-slate-600 mt-1">{task.description}</div>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center gap-3 mb-4">
            <AlertTriangle className="w-5 h-5 text-amber-600" />
            <h2 className="text-lg font-bold text-slate-900">{t.warningSigns}</h2>
          </div>
          {warningTasks.length === 0 ? (
            <p className="text-sm text-slate-500">No warning-sign tasks were recorded in the verified discharge plan.</p>
          ) : (
            <ul className="space-y-3">
              {warningTasks.map((task) => (
                <li key={task.id} className="rounded-xl border border-amber-200 bg-amber-50 p-3">
                  <div className="font-semibold text-amber-900">{task.title}</div>
                  <div className="text-xs text-amber-800 mt-1">{task.description}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center gap-3 mb-4">
          <ShieldAlert className="w-5 h-5 text-slate-700" />
          <h2 className="text-lg font-bold text-slate-900">{t.evidenceSources}</h2>
        </div>
        {tasks.filter((task) => task.sourceEvidence).length === 0 ? (
          <p className="text-sm text-slate-500">No source references are available for this plan.</p>
        ) : (
          <div className="space-y-3">
            {tasks
              .filter((task) => task.sourceEvidence)
              .slice(0, 6)
              .map((task) => (
                <div key={task.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <div className="font-semibold text-slate-800">{task.title}</div>
                  <div className="mt-1 text-xs text-slate-600">{task.sourceEvidence?.sourceDocument}</div>
                  <div className="mt-2 text-xs text-slate-500 leading-relaxed">“{task.sourceEvidence?.verbatimCitation}”</div>
                </div>
              ))}
          </div>
        )}
      </div>

      <EvidenceDrawer
        isOpen={!!evidenceTaskId}
        onClose={() => setEvidenceTaskId(null)}
        evidence={selectedEvidenceTask?.sourceEvidence || null}
        task={selectedEvidenceTask}
      />
    </div>
  );
}
