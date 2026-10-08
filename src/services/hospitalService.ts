import { HospitalCase, ReviewItem, AuditEvent, AgentWorkflowStep } from '../types/hospital';
import { mockHospitalCases, initialAuditEvents } from '../data/mockHospitalCases';
import { initialMockTasks } from '../data/mockTasks';
import { taskService } from './taskService';

let casesDatabase = [...mockHospitalCases];
let auditDatabase = [...initialAuditEvents];

export const hospitalService = {
  async getCases(): Promise<HospitalCase[]> {
    return Promise.resolve(casesDatabase);
  },

  async getCaseById(id: string): Promise<HospitalCase | null> {
    const found = casesDatabase.find((c) => c.id === id);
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
      status: targetCase.reviewItems.some((r) => r.status === 'PENDING')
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
    casesDatabase = casesDatabase.map((c) => {
      if (c.id !== caseId) return c;
      const updatedReviews = c.reviewItems.map((r) => {
        if (r.id !== reviewId) return r;
        return {
          ...r,
          status: action === 'REJECT' ? ('REJECTED' as const) : ('RESOLVED' as const),
          resolvedText: editedText || r.extractedText,
          resolvedBy: 'Care Coordinator',
        };
      });

      const hasPending = updatedReviews.some((r) => r.status === 'PENDING');

      return {
        ...c,
        reviewItems: updatedReviews,
        status: hasPending ? ('NEEDS_REVIEW' as const) : ('APPROVED' as const),
      };
    });

    const targetCase = casesDatabase.find((c) => c.id === caseId)!;

    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: new Date().toLocaleTimeString('en-GB', { hour12: false }),
      caseId,
      patientName: targetCase.patientName,
      action: `Clinical review item ${action.toLowerCase()}d`,
      performedBy: 'Care Coordinator',
      details: `Resolved safety review flag for field: ${targetCase.reviewItems.find((r) => r.id === reviewId)?.field}.`,
      type: 'REVIEW',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    return Promise.resolve(targetCase);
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
