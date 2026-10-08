import { HospitalCase, ReviewItem, AuditEvent, AgentWorkflowStep, ModifiedTaskPayload } from '../types/hospital';
import { mockHospitalCases, initialAuditEvents } from '../data/mockHospitalCases';
import { mockReviews } from '../data/mockReviews';
import { initialMockTasks } from '../data/mockTasks';
import { taskService } from './taskService';
import { CareTask } from '../types/task';

let casesDatabase = [...mockHospitalCases];
let auditDatabase = [...initialAuditEvents];
let reviewsDatabase = [...mockReviews];

export const hospitalService = {
  async getCases(): Promise<HospitalCase[]> {
    return Promise.resolve(casesDatabase);
  },

  async getCaseById(id: string): Promise<HospitalCase | null> {
    const found = casesDatabase.find((c) => c.id === id);
    return Promise.resolve(found || null);
  },

  async getReviews(): Promise<ReviewItem[]> {
    return Promise.resolve(reviewsDatabase);
  },

  async getReviewById(id: string): Promise<ReviewItem | null> {
    const found = reviewsDatabase.find((r) => r.id === id);
    return Promise.resolve(found || null);
  },

  async runAgentPipeline(
    caseId: string,
    onStepUpdate?: (steps: AgentWorkflowStep[]) => void
  ): Promise<HospitalCase> {
    const targetCase = casesDatabase.find((c) => c.id === caseId);
    if (!targetCase) throw new Error('Case not found');

    // Reset steps to running state
    let steps: AgentWorkflowStep[] = targetCase.workflowSteps.map((s) => ({ ...s, status: 'PENDING' }));

    for (let i = 0; i < steps.length; i++) {
      steps[i] = { ...steps[i], status: 'RUNNING' };
      if (onStepUpdate) onStepUpdate([...steps]);
      await new Promise((r) => setTimeout(r, 600));

      steps[i] = { ...steps[i], status: 'COMPLETED' };
      if (onStepUpdate) onStepUpdate([...steps]);
    }

    const updatedCase: HospitalCase = {
      ...targetCase,
      status: targetCase.reviewItems.some((r) => r.status === 'PENDING' || r.status === 'NEEDS_REVIEW')
        ? 'NEEDS_REVIEW'
        : 'APPROVED',
      tasks: initialMockTasks.slice(0, 4),
      workflowSteps: steps,
      updatedAt: new Date().toISOString(),
    };

    casesDatabase = casesDatabase.map((c) => (c.id === caseId ? updatedCase : c));

    // Log audit event
    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: new Date().toLocaleTimeString('en-GB', { hour12: false }),
      caseId,
      patientName: targetCase.patientName,
      action: 'Agentic follow-up pipeline executed',
      performedBy: 'Agentic Coordinator Suite v2.4',
      details: 'Extracted appointments, lab tests, wound care & warning signs with evidence citations.',
      type: 'PIPELINE',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    return Promise.resolve(updatedCase);
  },

  async resolveReviewItem(
    caseId: string,
    reviewId: string,
    action: 'APPROVE' | 'EDIT' | 'REJECT',
    editedText?: string
  ): Promise<HospitalCase> {
    return this.approveReview(reviewId, 'Resolved via quick review modal');
  },

  async approveReview(reviewId: string, reviewerNotes?: string): Promise<HospitalCase> {
    const targetReview = reviewsDatabase.find((r) => r.id === reviewId);
    if (!targetReview) throw new Error('Review not found');

    const now = new Date().toLocaleTimeString('en-GB', { hour12: false });

    // Update review item
    reviewsDatabase = reviewsDatabase.map((r) => {
      if (r.id !== reviewId) return r;
      return {
        ...r,
        status: 'APPROVED' as const,
        resolvedBy: 'Care Coordinator',
        resolvedAt: new Date().toISOString(),
        reviewerNotes: reviewerNotes || r.reviewerNotes,
        auditHistory: [
          ...r.auditHistory,
          {
            id: `aud-${Date.now()}`,
            timestamp: now,
            event: 'Reviewer approved task',
            actor: 'Care Coordinator',
            details: 'Item approved for inclusion in patient follow-up plan.',
          },
        ],
      };
    });

    // Sync task to Patient Dashboard
    const approvedCareTask: CareTask = {
      id: targetReview.taskId || `task-${Date.now()}`,
      title: targetReview.modifiedTask?.title || targetReview.field,
      description: targetReview.modifiedTask?.description || targetReview.extractedText,
      type: targetReview.taskType === 'MEDICATION' ? 'MEDICATION' : targetReview.taskType === 'APPOINTMENT' ? 'APPOINTMENT' : targetReview.taskType === 'TEST' ? 'TEST' : 'WOUND_CARE',
      status: 'PENDING',
      date: targetReview.modifiedTask?.date || '15 Oct 2026',
    };

    await taskService.addTask(approvedCareTask);

    // Audit log
    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: now,
      caseId: targetReview.caseId,
      patientName: targetReview.patientName,
      action: 'Safety review item APPROVED',
      performedBy: 'Care Coordinator',
      details: `Approved instruction "${targetReview.field}" for ${targetReview.patientName}. Synced to Patient Portal.`,
      type: 'REVIEW',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    const updatedCase = casesDatabase.find((c) => c.id === targetReview.caseId) || casesDatabase[0];
    return Promise.resolve(updatedCase);
  },

  async editAndApproveReview(
    reviewId: string,
    modifiedTask: ModifiedTaskPayload,
    reviewerNotes?: string
  ): Promise<HospitalCase> {
    const targetReview = reviewsDatabase.find((r) => r.id === reviewId);
    if (!targetReview) throw new Error('Review not found');

    const now = new Date().toLocaleTimeString('en-GB', { hour12: false });

    // Update review item with modified task
    reviewsDatabase = reviewsDatabase.map((r) => {
      if (r.id !== reviewId) return r;
      return {
        ...r,
        status: 'EDITED' as const,
        modifiedTask,
        resolvedText: modifiedTask.description,
        resolvedBy: 'Care Coordinator',
        resolvedAt: new Date().toISOString(),
        reviewerNotes: reviewerNotes || r.reviewerNotes,
        auditHistory: [
          ...r.auditHistory,
          {
            id: `aud-${Date.now()}-edit`,
            timestamp: now,
            event: 'Reviewer modified instruction details',
            actor: 'Care Coordinator',
            details: `Modified: "${modifiedTask.title} — ${modifiedTask.description}"`,
          },
          {
            id: `aud-${Date.now()}-appr`,
            timestamp: now,
            event: 'Reviewer approved modified task',
            actor: 'Care Coordinator',
            details: 'Approved modified item for inclusion in patient follow-up plan.',
          },
        ],
      };
    });

    // Sync modified task to Patient Dashboard
    const approvedCareTask: CareTask = {
      id: targetReview.taskId || `task-${Date.now()}`,
      title: modifiedTask.title,
      description: modifiedTask.description,
      type: modifiedTask.taskType === 'MEDICATION' ? 'MEDICATION' : modifiedTask.taskType === 'APPOINTMENT' ? 'APPOINTMENT' : modifiedTask.taskType === 'TEST' ? 'TEST' : 'WOUND_CARE',
      status: 'PENDING',
      date: modifiedTask.date,
    };

    await taskService.addTask(approvedCareTask);

    // Audit log
    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: now,
      caseId: targetReview.caseId,
      patientName: targetReview.patientName,
      action: 'Safety review item EDITED & APPROVED',
      performedBy: 'Care Coordinator',
      details: `Edited & approved instruction "${modifiedTask.title}" for ${targetReview.patientName}. Synced to Patient Portal.`,
      type: 'REVIEW',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    const updatedCase = casesDatabase.find((c) => c.id === targetReview.caseId) || casesDatabase[0];
    return Promise.resolve(updatedCase);
  },

  async rejectReview(
    reviewId: string,
    rejectionReason: string,
    reviewerNotes?: string
  ): Promise<HospitalCase> {
    const targetReview = reviewsDatabase.find((r) => r.id === reviewId);
    if (!targetReview) throw new Error('Review not found');

    const now = new Date().toLocaleTimeString('en-GB', { hour12: false });

    reviewsDatabase = reviewsDatabase.map((r) => {
      if (r.id !== reviewId) return r;
      return {
        ...r,
        status: 'REJECTED' as const,
        rejectionReason,
        resolvedBy: 'Care Coordinator',
        resolvedAt: new Date().toISOString(),
        reviewerNotes: reviewerNotes || r.reviewerNotes,
        auditHistory: [
          ...r.auditHistory,
          {
            id: `aud-${Date.now()}`,
            timestamp: now,
            event: 'Reviewer rejected item',
            actor: 'Care Coordinator',
            details: `Rejected: "${rejectionReason}"`,
          },
        ],
      };
    });

    // Audit log
    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: now,
      caseId: targetReview.caseId,
      patientName: targetReview.patientName,
      action: 'Safety review item REJECTED',
      performedBy: 'Care Coordinator',
      details: `Rejected instruction "${targetReview.field}" for ${targetReview.patientName}. Excluded from patient plan.`,
      type: 'REVIEW',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    const updatedCase = casesDatabase.find((c) => c.id === targetReview.caseId) || casesDatabase[0];
    return Promise.resolve(updatedCase);
  },

  async approveAndPublishPlan(caseId: string): Promise<HospitalCase> {
    casesDatabase = casesDatabase.map((c) => {
      if (c.id !== caseId) return c;
      return {
        ...c,
        status: 'PUBLISHED' as const,
        updatedAt: new Date().toISOString(),
      };
    });

    const targetCase = casesDatabase.find((c) => c.id === caseId)!;

    // Log audit event
    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: new Date().toLocaleTimeString('en-GB', { hour12: false }),
      caseId,
      patientName: targetCase.patientName,
      action: 'Follow-up plan approved & published',
      performedBy: 'Hospital Authority Care Coordinator',
      details: `Published approved follow-up plan for ${targetCase.patientName} (${targetCase.patientId}) to Patient Portal.`,
      type: 'PUBLISH',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    return Promise.resolve(targetCase);
  },

  async getAuditEvents(): Promise<AuditEvent[]> {
    return Promise.resolve(auditDatabase);
  },
};
