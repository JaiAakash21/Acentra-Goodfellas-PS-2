'use client';

import React, { useState, useEffect } from 'react';
import { HospitalHeader, HospitalTab } from '@/components/hospital/HospitalHeader';
import { HospitalSummaryCards } from '@/components/hospital/HospitalSummaryCards';
import { CaseSelector } from '@/components/hospital/CaseSelector';
import { DischargeSummaryInput } from '@/components/hospital/DischargeSummaryInput';
import { AgentWorkflowExecution } from '@/components/hospital/AgentWorkflowExecution';
import { GeneratedPlanSection } from '@/components/hospital/GeneratedPlanSection';
import { ApprovePublishBanner } from '@/components/hospital/ApprovePublishBanner';
import { HumanReviewModal } from '@/components/hospital/HumanReviewModal';
import { ReviewQueueView } from '@/components/hospital/ReviewQueueView';
import { CasesView } from '@/components/hospital/CasesView';
import { AuditLogView } from '@/components/hospital/AuditLogView';
import { EvidenceDrawer } from '@/components/patient/EvidenceDrawer';

import { hospitalService } from '@/services/hospitalService';
import { evidenceService } from '@/services/evidenceService';
import { taskService } from '@/services/taskService';
import { HospitalCase, AuditEvent, ReviewItem } from '@/types/hospital';
import { Evidence } from '@/types/evidence';
import { CareTask } from '@/types/task';

export default function HospitalPage() {
  const [activeTab, setActiveTab] = useState<HospitalTab>('dashboard');
  const [cases, setCases] = useState<HospitalCase[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string>('');
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [isPipelineRunning, setIsPipelineRunning] = useState<boolean>(false);
  const [allTasks, setAllTasks] = useState<CareTask[]>([]);

  // Evidence Drawer State
  const [selectedEvidenceTaskId, setSelectedEvidenceTaskId] = useState<string | null>(null);
  const [evidenceTask, setEvidenceTask] = useState<CareTask | null>(null);
  const [evidence, setEvidence] = useState<Evidence | null>(null);

  // Human Review Modal State
  const [reviewModalItem, setReviewModalItem] = useState<{ caseId: string; item: ReviewItem } | null>(null);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    const fetchedCases = await hospitalService.getCases();
    setCases(fetchedCases);
    const fetchedAudit = await hospitalService.getAuditEvents();
    setAuditEvents(fetchedAudit);
    const tasks = await taskService.getTasks();
    setAllTasks(tasks);
  };

  const selectedCase = cases.find((c) => c.id === selectedCaseId) || cases[0];

  const handleRunPipeline = async (customSummaryText?: string, caseId?: string) => {
    const pipelineCase = caseId ? await hospitalService.getCaseById(caseId) : selectedCase;
    if (!pipelineCase) return;
    setSelectedCaseId(pipelineCase.id);
    setIsPipelineRunning(true);
    await hospitalService.runAgentPipeline(pipelineCase.id, customSummaryText, (steps) => {
      setCases((prev) =>
        prev.map((c) => (c.id === pipelineCase.id ? { ...c, workflowSteps: steps } : c))
      );
    });
    setIsPipelineRunning(false);
    await loadData();
  };

  const handleInspectEvidence = async (taskId: string) => {
    setSelectedEvidenceTaskId(taskId);
    const foundTask = allTasks.find((t) => t.id === taskId) || allTasks[0];
    setEvidenceTask(foundTask);
    const ev = await evidenceService.getTaskEvidence(taskId);
    setEvidence(ev);
  };

  const handleOpenReviewModal = (caseId: string, reviewId: string) => {
    const targetCase = cases.find((c) => c.id === caseId);
    if (!targetCase) return;
    const item = targetCase.reviewItems.find((r) => r.id === reviewId);
    if (item) setReviewModalItem({ caseId, item });
  };

  const handleResolveReview = async (action: 'APPROVE' | 'EDIT' | 'REJECT', editedText?: string) => {
    if (!reviewModalItem) return;
    await hospitalService.resolveReviewItem(
      reviewModalItem.caseId,
      reviewModalItem.item.id,
      action,
      editedText
    );
    setReviewModalItem(null);
    await loadData();
  };

  const handleApproveAndPublish = async () => {
    if (!selectedCase) return;
    await hospitalService.approveAndPublishPlan(selectedCase.id);
    await loadData();
  };

  // Metrics
  const activeCasesCount = cases.length;
  const pendingReviewsCount = cases.flatMap((c) => c.reviewItems).filter((r) => r.status === 'PENDING').length;
  const tasksGeneratedCount = allTasks.length;
  const criticalItemsCount = cases
    .flatMap((c) => c.reviewItems)
    .filter((r) => r.priority === 'CRITICAL' && (r.status === 'PENDING' || r.status === 'NEEDS_REVIEW')).length;

  const currentCaseTasks = !selectedCase
    ? []
    : selectedCase.tasks.length > 0
      ? selectedCase.tasks
      : allTasks.filter((task) => task.caseId === selectedCase.id);

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-900 font-sans flex flex-col">
      {/* Header */}
      <HospitalHeader
        activeTab={activeTab}
        onTabChange={setActiveTab}
        pendingReviewCount={pendingReviewsCount}
      />

      {/* Main Body */}
      <main className="max-w-7xl mx-auto px-4 sm:px-8 py-8 flex-1 w-full space-y-8">
        {activeTab === 'dashboard' && selectedCase && (
          <>
            {/* Operational Summary Cards */}
            <HospitalSummaryCards
              activeCasesCount={activeCasesCount}
              pendingReviewsCount={pendingReviewsCount}
              tasksGeneratedCount={tasksGeneratedCount}
              criticalItemsCount={criticalItemsCount}
            />

            {/* Case Selector */}
            <CaseSelector
              cases={cases}
              selectedCaseId={selectedCaseId}
              onSelectCase={setSelectedCaseId}
            />

            {/* Pipeline & Ingestion Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              <DischargeSummaryInput
                selectedCase={selectedCase}
                onRunPipeline={handleRunPipeline}
                isPipelineRunning={isPipelineRunning}
                onCaseCreated={(newCase) => {
                  setCases((prev) => [newCase, ...prev.filter((item) => item.id !== newCase.id)]);
                  setSelectedCaseId(newCase.id);
                }}
              />

              <AgentWorkflowExecution
                steps={selectedCase.workflowSteps}
                isPipelineRunning={isPipelineRunning}
              />
            </div>

            {/* Generated Plan Section */}
            <GeneratedPlanSection
              selectedCase={selectedCase}
              tasks={currentCaseTasks}
              onInspectEvidence={handleInspectEvidence}
              onOpenReviewModal={() => {
                const pending = selectedCase.reviewItems.find((r) => r.status === 'PENDING');
                if (pending) handleOpenReviewModal(selectedCase.id, pending.id);
              }}
            />

            {/* Approve & Publish CTA Banner */}
            <ApprovePublishBanner
              onApproveAndPublish={handleApproveAndPublish}
              isPublished={selectedCase.status === 'PUBLISHED' || selectedCase.status === 'APPROVED'}
              hasPendingReviews={selectedCase.reviewItems.some((r) => r.status === 'PENDING')}
            />
          </>
        )}

        {activeTab === 'cases' && (
          <CasesView
            cases={cases}
            onSelectCase={(id) => {
              setSelectedCaseId(id);
              setActiveTab('dashboard');
            }}
          />
        )}

        {activeTab === 'review-queue' && (
          <ReviewQueueView
            cases={cases}
            onOpenReviewModal={handleOpenReviewModal}
          />
        )}

        {activeTab === 'activity' && (
          <AuditLogView events={auditEvents} />
        )}
      </main>

      {/* Clinical Source Evidence Drawer */}
      <EvidenceDrawer
        isOpen={!!selectedEvidenceTaskId}
        onClose={() => setSelectedEvidenceTaskId(null)}
        evidence={evidence}
        task={evidenceTask}
      />

      {/* Human Review Modal */}
      {reviewModalItem && (
        <HumanReviewModal
          isOpen={!!reviewModalItem}
          onClose={() => setReviewModalItem(null)}
          reviewItem={reviewModalItem.item}
          onResolve={handleResolveReview}
        />
      )}
    </div>
  );
}
