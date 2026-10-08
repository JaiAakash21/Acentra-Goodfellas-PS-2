'use client';

import React, { useState, useEffect } from 'react';
import { Sidebar } from '@/components/patient/Sidebar';
import { TopBar } from '@/components/patient/TopBar';
import { PatientHeader } from '@/components/patient/PatientHeader';
import { CarePlanProgress } from '@/components/patient/CarePlanProgress';
import { CriticalWarnings } from '@/components/patient/CriticalWarnings';
import { FollowUpTimeline } from '@/components/patient/FollowUpTimeline';
import { TaskSection } from '@/components/patient/TaskSection';
import { MiniCalendar } from '@/components/patient/MiniCalendar';
import { TasksForDate } from '@/components/patient/TasksForDate';
import { TodaysTasks } from '@/components/patient/TodaysTasks';
import { EvidenceDrawer } from '@/components/patient/EvidenceDrawer';
import { ProviderModal } from '@/components/patient/ProviderModal';
import { AssistantModal } from '@/components/patient/AssistantModal';

import { patientService } from '@/services/patientService';
import { taskService } from '@/services/taskService';
import { providerService } from '@/services/providerService';
import { TimelineEvent } from '@/types/timeline';

import { Patient } from '@/types/patient';
import { CareTask } from '@/types/task';
import { Evidence } from '@/types/evidence';
import { Provider } from '@/types/provider';

export default function PatientDashboard() {
  const [patient, setPatient] = useState<Patient | null>(null);
  const [tasks, setTasks] = useState<CareTask[]>([]);
  const [loaded, setLoaded] = useState<boolean>(false);
  const [selectedDate, setSelectedDate] = useState<string>(new Date().toISOString().slice(0, 10));

  // Modals & Drawers state
  const [evidenceTaskId, setEvidenceTaskId] = useState<string | null>(null);
  const [providerId, setProviderId] = useState<string | null>(null);
  const [selectedProvider, setSelectedProvider] = useState<Provider | null>(null);
  const [isAssistantOpen, setIsAssistantOpen] = useState<boolean>(false);

  useEffect(() => {
    let isActive = true;

    async function loadDashboard() {
      const patientData = await patientService.getPatientProfile();
      const taskList = patientData?.caseId ? await taskService.getTasks(patientData.caseId) : [];
      if (!isActive) return;
      setPatient(patientData);
      setTasks(taskList);
      setLoaded(true);
    }

    const refreshWhenVisible = () => {
      if (document.visibilityState === 'visible') void loadDashboard();
    };

    void loadDashboard();
    const refreshInterval = window.setInterval(refreshWhenVisible, 5000);
    window.addEventListener('focus', refreshWhenVisible);
    document.addEventListener('visibilitychange', refreshWhenVisible);

    return () => {
      isActive = false;
      window.clearInterval(refreshInterval);
      window.removeEventListener('focus', refreshWhenVisible);
      document.removeEventListener('visibilitychange', refreshWhenVisible);
    };
  }, []);

  const handleToggleTaskStatus = async (taskId: string) => {
    const targetTask = tasks.find((t) => t.id === taskId);
    if (!targetTask) return;

    const newStatus = targetTask.status === 'COMPLETED' ? 'PENDING' : 'COMPLETED';

    // Update via service layer
    await taskService.updateTaskStatus(taskId, newStatus);

    // Update local state
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, status: newStatus } : t))
    );
  };

  const handleOpenProviderModal = async (provId: string) => {
    const prov = await providerService.getProviderById(provId);
    setSelectedProvider(prov);
    setProviderId(provId);
  };

  if (!patient) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900 text-cyan-400 font-bold">
        {loaded ? 'No care plan has been published yet.' : 'Loading Patient Care Plan...'}
      </div>
    );
  }

  // Dynamic progress metrics
  const completedCount = tasks.filter((t) => t.status === 'COMPLETED').length;
  const underReviewCount = tasks.filter((t) => t.status === 'NEEDS_REVIEW').length;
  const totalItems = tasks.length;
  const pendingCount = totalItems - completedCount - underReviewCount;
  const progressPercentage = totalItems ? Math.round((completedCount / totalItems) * 100) : 0;

  const timelineEvents: TimelineEvent[] = [
    {
      id: 'discharge',
      date: patient.dischargeDate,
      title: 'Discharged',
      subtitle: patient.hospital,
      status: 'DISCHARGED',
      location: patient.hospital,
      iconType: 'discharged',
    },
    ...tasks
      .filter((t) => t.date)
      .map((t) => ({
        id: t.id,
        date: t.date as string,
        title: t.title,
        subtitle: t.status,
        status: t.status === 'NEEDS_REVIEW' ? 'UNDER_REVIEW' : t.status,
        location: t.location || '',
        iconType: t.type === 'APPOINTMENT' ? 'cardiology' : t.type === 'TEST' ? 'test' : 'wound',
      })),
  ]
    .filter((e) => e.date)
    .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
    .slice(0, 5);

  // Selected task for evidence drawer
  const activeEvidenceTask = tasks.find((t) => t.id === evidenceTaskId) || null;

  return (
    <div className="flex min-h-screen bg-slate-100 font-sans">
      {/* Sidebar Navigation */}
      <Sidebar onOpenAssistant={() => setIsAssistantOpen(true)} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
        {/* Top Controls Header Bar */}
        <TopBar patient={patient} />

        {/* Dashboard Main Workspace */}
        <main className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-7xl mx-auto w-full">
          {/* 1. Hero Patient Welcome Header */}
          <PatientHeader
            patient={patient}
            onOpenAssistant={() => setIsAssistantOpen(true)}
          />

          {/* 2. Care Plan Progress Overview */}
          <CarePlanProgress
            completedCount={completedCount}
            totalCount={totalItems}
            pendingCount={pendingCount}
            underReviewCount={underReviewCount}
            percentage={progressPercentage}
          />

          {/* 3. Critical Warning Banner */}
          <CriticalWarnings patient={patient} tasks={tasks} />

          {/* 4. Follow-up Timeline */}
          <FollowUpTimeline events={timelineEvents} />

          {/* 5. Main 2-Column Content Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Left Main Column: Actionable Tasks (8 Cols) */}
            <div className="lg:col-span-8 space-y-6">
              <TaskSection
                tasks={tasks}
                onOpenEvidence={(id) => setEvidenceTaskId(id)}
                onOpenProvider={handleOpenProviderModal}
                onToggleStatus={handleToggleTaskStatus}
              />
            </div>

            {/* Right Sidebar Column: Mini Calendar & Today's Checklist (4 Cols) */}
            <div className="lg:col-span-4 space-y-6">
              {/* Mini Calendar */}
              <MiniCalendar
                selectedDate={selectedDate}
                onSelectDate={(date) => setSelectedDate(date)}
                tasks={tasks}
              />

              {/* Tasks for Clicked Date */}
              <TasksForDate selectedDate={selectedDate} tasks={tasks} />

              {/* Today's Tasks Checklist */}
              <TodaysTasks
                tasks={tasks}
                onToggleStatus={handleToggleTaskStatus}
                onOpenEvidence={(id) => setEvidenceTaskId(id)}
              />
            </div>
          </div>
        </main>
      </div>

      {/* Modals & Drawers */}
      <EvidenceDrawer
        isOpen={!!evidenceTaskId}
        onClose={() => setEvidenceTaskId(null)}
        evidence={activeEvidenceTask?.sourceEvidence || null}
        task={activeEvidenceTask}
      />

      <ProviderModal
        isOpen={!!providerId}
        onClose={() => setProviderId(null)}
        provider={selectedProvider}
      />

      <AssistantModal
        isOpen={isAssistantOpen}
        onClose={() => setIsAssistantOpen(false)}
      />
    </div>
  );
}
