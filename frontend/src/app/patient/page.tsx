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
import { mockTimelineEvents } from '@/data/mockTimeline';

import { Patient } from '@/types/patient';
import { CareTask } from '@/types/task';
import { Evidence } from '@/types/evidence';
import { Provider } from '@/types/provider';

export default function PatientDashboard() {
  const [patient, setPatient] = useState<Patient | null>(null);
  const [tasks, setTasks] = useState<CareTask[]>([]);
  const [selectedDate, setSelectedDate] = useState<string>('2026-10-08');

  // Modals & Drawers state
  const [evidenceTaskId, setEvidenceTaskId] = useState<string | null>(null);
  const [providerId, setProviderId] = useState<string | null>(null);
  const [selectedProviders, setSelectedProviders] = useState<Provider[]>([]);
  const [isAssistantOpen, setIsAssistantOpen] = useState<boolean>(false);

  useEffect(() => {
    // Initialize dashboard data via service layer
    async function loadDashboard() {
      const patientData = await patientService.getPatientProfile('SYN-PAT-001');
      const taskList = await taskService.getTasks('SYN-PAT-001');
      setPatient(patientData);
      setTasks(taskList);
    }
    loadDashboard();
  }, []);

  const handleToggleTaskStatus = async (taskId: string) => {
    const targetTask = tasks.find((t) => t.id === taskId);
    if (!targetTask) return;

    const newStatus = targetTask.status === 'COMPLETED' ? 'PENDING' : 'COMPLETED';

    // Update via service layer
    const updated = await taskService.updateTaskStatus(taskId, newStatus);

    // Update local state
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, status: newStatus } : t))
    );
  };

  const handleOpenProviderModal = async (task: CareTask) => {
    const allProviders = await providerService.getProviders();
    
    let filtered = allProviders;
    if (task.type === 'TEST') {
      // Strictly only show diagnostic, pathology, lab, or hematology centers for tests
      filtered = allProviders.filter(p => 
        (p.specialty || '').toLowerCase().includes('diagnostic') || 
        (p.specialty || '').toLowerCase().includes('pathology') || 
        (p.specialty || '').toLowerCase().includes('hematology') ||
        (p.facility || '').toLowerCase().includes('diagnostic') ||
        (p.name || '').toLowerCase().includes('lab')
      );
    } else if (task.type === 'APPOINTMENT' || task.type === 'FOLLOW_UP') {
      // Show cardiologists and relevant clinics for appointments
      filtered = allProviders.filter(p => 
        (p.specialty || '').toLowerCase().includes('cardiology') ||
        (p.specialty || '').toLowerCase().includes('physician')
      );
    }
    
    // Sort by compatibility highest first
    filtered.sort((a, b) => b.compatibility - a.compatibility);

    setSelectedProviders(filtered);
    setProviderId('open'); // Keeps modal open flag
  };

  if (!patient) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900 text-cyan-400 font-bold">
        Loading Patient Care Plan...
      </div>
    );
  }

  // Dynamic progress metrics
  const completedCount = tasks.filter((t) => t.status === 'COMPLETED').length;
  const underReviewCount = tasks.filter((t) => t.status === 'NEEDS_REVIEW').length;
  const totalSyntheticItems = 31; // Extracted items count as per discharge record
  const pendingCount = totalSyntheticItems - completedCount - underReviewCount;
  const progressPercentage = Math.round((completedCount / totalSyntheticItems) * 100);

  // Selected task for evidence drawer
  const activeEvidenceTask = tasks.find((t) => t.id === evidenceTaskId) || null;

  return (
    <>
      {/* Dashboard Main Workspace */}
      <div className="p-4 sm:p-6 lg:p-8 space-y-6 max-w-7xl mx-auto w-full">
        {/* 1. Hero Patient Welcome Header */}
        <PatientHeader
          patient={patient}
          onOpenAssistant={() => setIsAssistantOpen(true)}
        />

        {/* 2. Care Plan Progress Overview */}
        <CarePlanProgress
          completedCount={completedCount}
          totalCount={totalSyntheticItems}
          pendingCount={pendingCount}
          underReviewCount={underReviewCount}
          percentage={progressPercentage}
        />

        {/* 3. Critical Warning Banner */}
        <CriticalWarnings patient={patient} tasks={tasks} />

        {/* 4. Follow-up Timeline */}
        <FollowUpTimeline events={mockTimelineEvents} />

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
        providers={selectedProviders}
        title={selectedProviders.length > 0 && (selectedProviders[0].specialty || '').toLowerCase().includes('cardio') ? 'Nearby Specialists & Clinics' : 'Nearby Diagnostic Centers'}
      />

      <AssistantModal
        isOpen={isAssistantOpen}
        onClose={() => setIsAssistantOpen(false)}
      />
    </>
  );
}
