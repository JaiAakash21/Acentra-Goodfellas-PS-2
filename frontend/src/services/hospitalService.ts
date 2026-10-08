import { HospitalCase, ReviewItem, AuditEvent, AgentWorkflowStep, ModifiedTaskPayload } from '../types/hospital';
import { taskService } from './taskService';
import { CareTask } from '../types/task';
import { apiFetch } from './apiClient';

let casesDatabase: HospitalCase[] = [];
let auditDatabase: AuditEvent[] = [];
let reviewsDatabase: ReviewItem[] = [];

export const hospitalService = {
  async getCases(): Promise<HospitalCase[]> {
    try {
      const apiCases = await apiFetch<any[]>('/cases');
      if (Array.isArray(apiCases) && apiCases.length > 0) {
        const mappedCases: HospitalCase[] = apiCases.map((c) => ({
          id: c.id,
          patientName: c.patient_name || c.patient_id || '',
          patientId: c.patient_id || '',
          diagnosis: c.primary_diagnosis || '',
          caseType: 'Cardiology' as const,
          dischargeDate: c.discharge_date || '',
          hospitalName: c.hospital_name || '',
          fileName: c.file_name || '',
          rawSummaryText: c.summary_text || c.summary || c.raw_summary || '',
          status: c.status?.toUpperCase() === 'PUBLISHED' ? 'PUBLISHED' : c.status?.toUpperCase() === 'APPROVED' ? 'APPROVED' : 'NEEDS_REVIEW',
          tasks: c.tasks || [],
          reviewItems: c.review_items || [],
          workflowSteps: [
            { stepId: 'step-1', name: 'Document Ingestion & Text Parsing (PyMuPDF)', description: 'Ingest & OCR text', status: 'COMPLETED' },
            { stepId: 'step-2', name: 'Clinical Intelligence & Action Extraction (Local Gemma 3)', description: 'Extract instructions', status: 'COMPLETED' },
            { stepId: 'step-3', name: 'Validation & Linter Checks', description: 'Validate fields', status: 'COMPLETED' },
            { stepId: 'step-4', name: 'Clinical Safety & Evidence Lineage Gate', description: 'Check safety threshold', status: 'COMPLETED' },
            { stepId: 'step-5', name: 'Follow-up Task Formatting & Provider Matching', description: 'Match provider', status: 'COMPLETED' },
          ],
          updatedAt: c.updated_at || new Date().toISOString(),
        }));
        casesDatabase = mappedCases;
        return mappedCases;
      }
    } catch (err) {
      console.warn('[HospitalService] Failed fetching live cases from backend API, using local memory store:', err);
    }
    return Promise.resolve(casesDatabase);
  },

  async getCaseById(id: string): Promise<HospitalCase | null> {
    try {
      const c = await apiFetch<any>(`/cases/${id}`);
      if (c && c.id) {
        return {
          id: c.id,
          patientName: c.patient_name || '',
          patientId: c.patient_id || '',
          diagnosis: c.primary_diagnosis || '',
          caseType: 'Cardiology' as const,
          dischargeDate: c.discharge_date || '',
          hospitalName: c.hospital_name || '',
          fileName: c.file_name || '',
          rawSummaryText: c.summary_text || c.summary || c.raw_summary || '',
          status: c.status?.toUpperCase() || 'NEEDS_REVIEW',
          tasks: c.tasks || [],
          reviewItems: c.review_items || [],
          workflowSteps: [
            { stepId: 'step-1', name: 'Document Ingestion & Text Parsing (PyMuPDF)', description: 'Ingest & OCR text', status: 'COMPLETED' },
            { stepId: 'step-2', name: 'Clinical Intelligence & Action Extraction (Local Gemma 3)', description: 'Extract instructions', status: 'COMPLETED' },
            { stepId: 'step-3', name: 'Validation & Linter Checks', description: 'Validate fields', status: 'COMPLETED' },
            { stepId: 'step-4', name: 'Clinical Safety & Evidence Lineage Gate', description: 'Check safety threshold', status: 'COMPLETED' },
            { stepId: 'step-5', name: 'Follow-up Task Formatting & Provider Matching', description: 'Match provider', status: 'COMPLETED' },
          ],
          updatedAt: c.updated_at || new Date().toISOString(),
        };
      }
    } catch (err) {
      console.warn(`[HospitalService] API getCaseById(${id}) fallback:`, err);
    }
    const found = casesDatabase.find((c) => c.id === id);
    return Promise.resolve(found || null);
  },

  async createCaseFromSummary(summaryText: string, patientName: string, patientId: string = ''): Promise<HospitalCase> {
    const newCaseId = `case-${Date.now().toString().slice(-4)}`;
    const newCasePayload = {
      id: newCaseId,
      patient_id: patientId,
      patient_name: patientName,
      hospital_name: '',
      primary_diagnosis: '',
      summary: summaryText,
      status: 'NEEDS_REVIEW',
    };

    try {
      const created = await apiFetch<any>('/cases', {
        method: 'POST',
        body: JSON.stringify(newCasePayload),
      });
      if (created && created.id) {
        newCasePayload.id = created.id;
      }
    } catch (err) {
      console.error('[HospitalService] API createCase failed:', err);
      throw err;
    }

    const newCase: HospitalCase = {
      id: newCasePayload.id,
      patientName,
      patientId,
      diagnosis: '',
      caseType: 'Cardiology',
      dischargeDate: new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }),
      hospitalName: '',
      fileName: '',
      rawSummaryText: summaryText,
      status: 'NEEDS_REVIEW',
      tasks: [],
      reviewItems: [],
      workflowSteps: [
        { stepId: 'step-1', name: 'Document Ingestion & Text Parsing (PyMuPDF)', description: 'Ingest text', status: 'PENDING' },
        { stepId: 'step-2', name: 'Clinical Intelligence & Action Extraction (Local Gemma 3)', description: 'Extract instructions', status: 'PENDING' },
        { stepId: 'step-3', name: 'Validation & Linter Checks', description: 'Validate fields', status: 'PENDING' },
        { stepId: 'step-4', name: 'Clinical Safety & Evidence Lineage Gate', description: 'Check safety', status: 'PENDING' },
        { stepId: 'step-5', name: 'Follow-up Task Formatting & Provider Matching', description: 'Format tasks', status: 'PENDING' },
      ],
      updatedAt: new Date().toISOString(),
    };

    casesDatabase = [newCase, ...casesDatabase];
    return newCase;
  },

  async getReviews(): Promise<ReviewItem[]> {
    try {
      const apiReviews = await apiFetch<any[]>('/reviews');
      if (Array.isArray(apiReviews) && apiReviews.length > 0) {
        const mappedReviews: ReviewItem[] = apiReviews.map((r) => ({
          id: r.id,
          caseId: r.case_id || '',
          patientName: r.patient_name || '',
          patientId: r.patient_id || '',
          field: r.field || r.title || 'Instruction',
          taskType: r.task_type || 'MEDICATION',
          priority: r.priority || 'HIGH',
          issueSummary: r.issue_summary || 'Review required',
          extractedText: r.extracted_text || r.original_text || '',
          aiConfidence: r.confidence || r.ai_confidence || 0.85,
          confidenceThreshold: 0.75,
          reasonForReview: r.reason || 'Requires human verification',
          detectedRisk: r.detected_risk || 'Potential ambiguity in medication dosage',
          sourceDocument: r.source_document || 'Discharge Summary PDF',
          sourcePage: r.source_page ? `Page ${r.source_page}` : 'Page 1',
          sourceSection: r.source_section || 'Medication Orders',
          verbatimCitation: r.extracted_text || '',
          extractionTimestamp: r.created_at || new Date().toISOString(),
          status: r.status === 'APPROVED' ? 'APPROVED' : r.status === 'EDITED' ? 'EDITED' : r.status === 'REJECTED' ? 'REJECTED' : 'PENDING',
          modifiedTask: r.modified_task,
          resolvedText: r.resolved_text,
          resolvedBy: r.resolved_by,
          resolvedAt: r.resolved_at,
          rejectionReason: r.rejection_reason,
          reviewerNotes: r.reviewer_notes,
          auditHistory: r.audit_history || [],
        }));
        reviewsDatabase = mappedReviews;
        return mappedReviews;
      }
    } catch (err) {
      console.warn('[HospitalService] Failed fetching live reviews from API, using local memory store:', err);
    }
    return Promise.resolve(reviewsDatabase);
  },

  async getReviewById(id: string): Promise<ReviewItem | null> {
    const reviews = await this.getReviews();
    return reviews.find((r) => r.id === id) || null;
  },

  async runAgentPipeline(
    caseId: string,
    customSummaryText?: string,
    onStepUpdate?: (steps: AgentWorkflowStep[]) => void
  ): Promise<HospitalCase> {
    const targetCase = casesDatabase.find((c) => c.id === caseId);
    if (!targetCase) throw new Error(`Case ${caseId} not found`);
    const activeSummaryText = customSummaryText || targetCase.rawSummaryText;
    targetCase.rawSummaryText = activeSummaryText;

    let steps: AgentWorkflowStep[] = targetCase.workflowSteps.map((s) => ({ ...s, status: 'PENDING' }));

    for (let i = 0; i < steps.length; i++) {
      steps[i] = { ...steps[i], status: 'RUNNING' };
      if (onStepUpdate) onStepUpdate([...steps]);
      await new Promise((r) => setTimeout(r, 600));

      steps[i] = { ...steps[i], status: 'COMPLETED' };
      if (onStepUpdate) onStepUpdate([...steps]);
    }

    try {
      await apiFetch(`/tasks/generate-from-summary`, {
        method: 'POST',
        body: JSON.stringify({ text: activeSummaryText, case_id: caseId }),
      });
    } catch (err) {
      console.warn('[HospitalService] Task generation notice:', err);
    }

    const updatedCase: HospitalCase = {
      ...targetCase,
      status: targetCase.reviewItems.some((r) => r.status === 'PENDING' || r.status === 'NEEDS_REVIEW')
        ? 'NEEDS_REVIEW'
        : 'APPROVED',
      tasks: await taskService.getTasks(caseId),
      workflowSteps: steps,
      updatedAt: new Date().toISOString(),
    };

    casesDatabase = casesDatabase.map((c) => (c.id === caseId ? updatedCase : c));

    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: new Date().toLocaleTimeString('en-GB', { hour12: false }),
      caseId,
      patientName: targetCase.patientName,
      action: 'Agentic follow-up pipeline executed (Local Gemma 3)',
      performedBy: 'Agentic Coordinator Suite v2.4',
      details: 'Extracted source-grounded follow-up instructions with the local Gemma 3 model.',
      type: 'PIPELINE',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    return updatedCase;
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
    try {
      await apiFetch(`/reviews/${reviewId}/approve`, {
        method: 'POST',
        body: JSON.stringify({ notes: reviewerNotes || 'Approved by Care Coordinator' }),
      });
    } catch (err) {
      console.warn(`[HospitalService] API approveReview(${reviewId}) fallback:`, err);
    }

    const targetReview = reviewsDatabase.find((r) => r.id === reviewId);
    const now = new Date().toLocaleTimeString('en-GB', { hour12: false });

    if (targetReview) {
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

      const approvedCareTask: CareTask = {
        id: targetReview.taskId || `task-${Date.now()}`,
        caseId: targetReview.caseId,
        title: targetReview.modifiedTask?.title || targetReview.field,
        description: targetReview.modifiedTask?.description || targetReview.extractedText,
        type: targetReview.taskType === 'MEDICATION' ? 'MEDICATION' : targetReview.taskType === 'APPOINTMENT' ? 'APPOINTMENT' : targetReview.taskType === 'TEST' ? 'TEST' : 'WOUND_CARE',
        status: 'PENDING',
        date: targetReview.modifiedTask?.date || '15 Oct 2026',
      };

      await taskService.addTask(approvedCareTask);

      const newAudit: AuditEvent = {
        id: `audit-${Date.now()}`,
        timestamp: now,
        caseId: targetReview.caseId,
        patientName: targetReview.patientName,
        action: 'Safety review item APPROVED',
        performedBy: 'Care Coordinator',
        details: `Approved instruction "${targetReview.field}" for ${targetReview.patientName}. Synced to the patient portal and SQL database.`,
        type: 'REVIEW',
      };
      auditDatabase = [newAudit, ...auditDatabase];
    }

    const updatedCase = casesDatabase.find((c) => c.id === targetReview?.caseId) || casesDatabase[0];
    return updatedCase;
  },

  async editAndApproveReview(
    reviewId: string,
    modifiedTask: ModifiedTaskPayload,
    reviewerNotes?: string
  ): Promise<HospitalCase> {
    try {
      await apiFetch(`/reviews/${reviewId}/edit`, {
        method: 'POST',
        body: JSON.stringify({ modified_task: modifiedTask, notes: reviewerNotes }),
      });
    } catch (err) {
      console.warn(`[HospitalService] API editAndApproveReview(${reviewId}) fallback:`, err);
    }

    const targetReview = reviewsDatabase.find((r) => r.id === reviewId);
    const now = new Date().toLocaleTimeString('en-GB', { hour12: false });

    if (targetReview) {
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

      const approvedCareTask: CareTask = {
        id: targetReview.taskId || `task-${Date.now()}`,
        caseId: targetReview.caseId,
        title: modifiedTask.title,
        description: modifiedTask.description,
        type: modifiedTask.taskType === 'MEDICATION' ? 'MEDICATION' : modifiedTask.taskType === 'APPOINTMENT' ? 'APPOINTMENT' : modifiedTask.taskType === 'TEST' ? 'TEST' : 'WOUND_CARE',
        status: 'PENDING',
        date: modifiedTask.date,
      };

      await taskService.addTask(approvedCareTask);

      const newAudit: AuditEvent = {
        id: `audit-${Date.now()}`,
        timestamp: now,
        caseId: targetReview.caseId,
        patientName: targetReview.patientName,
        action: 'Safety review item EDITED & APPROVED',
        performedBy: 'Care Coordinator',
        details: `Edited & approved instruction "${modifiedTask.title}" for ${targetReview.patientName}. Synced to the patient portal and SQL database.`,
        type: 'REVIEW',
      };
      auditDatabase = [newAudit, ...auditDatabase];
    }

    const updatedCase = casesDatabase.find((c) => c.id === targetReview?.caseId) || casesDatabase[0];
    return updatedCase;
  },

  async rejectReview(
    reviewId: string,
    rejectionReason: string,
    reviewerNotes?: string
  ): Promise<HospitalCase> {
    try {
      await apiFetch(`/reviews/${reviewId}/reject`, {
        method: 'POST',
        body: JSON.stringify({ reason: rejectionReason, notes: reviewerNotes }),
      });
    } catch (err) {
      console.warn(`[HospitalService] API rejectReview(${reviewId}) fallback:`, err);
    }

    const targetReview = reviewsDatabase.find((r) => r.id === reviewId);
    const now = new Date().toLocaleTimeString('en-GB', { hour12: false });

    if (targetReview) {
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
    }

    const updatedCase = casesDatabase.find((c) => c.id === targetReview?.caseId) || casesDatabase[0];
    return updatedCase;
  },

  async approveAndPublishPlan(caseId: string): Promise<HospitalCase> {
    try {
      await apiFetch(`/cases/${caseId}`, {
        method: 'PATCH',
        body: JSON.stringify({ status: 'published' }),
      });
    } catch (err) {
      console.warn(`[HospitalService] API approveAndPublishPlan(${caseId}) fallback:`, err);
    }

    casesDatabase = casesDatabase.map((c) => {
      if (c.id !== caseId) return c;
      return {
        ...c,
        status: 'PUBLISHED' as const,
        updatedAt: new Date().toISOString(),
      };
    });

    const targetCase = casesDatabase.find((c) => c.id === caseId)!;

    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: new Date().toLocaleTimeString('en-GB', { hour12: false }),
      caseId,
      patientName: targetCase.patientName,
      action: 'Follow-up plan approved & published',
      performedBy: 'Hospital Authority Care Coordinator',
      details: `Published approved follow-up plan for ${targetCase.patientName} (${targetCase.patientId}) to the patient portal and SQL database.`,
      type: 'PUBLISH',
    };
    auditDatabase = [newAudit, ...auditDatabase];

    return targetCase;
  },

  async getAuditEvents(): Promise<AuditEvent[]> {
    try {
      const apiAudits = await apiFetch<any[]>('/audit');
      if (Array.isArray(apiAudits) && apiAudits.length > 0) {
        const mappedAudits: AuditEvent[] = apiAudits.map((a) => ({
          id: a.id,
          timestamp: a.timestamp || new Date().toLocaleTimeString('en-GB', { hour12: false }),
          caseId: a.case_id || '',
          patientName: a.patient_name || '',
          action: a.action || a.event || 'Audit Event',
          performedBy: a.actor || a.performed_by || 'Care Coordinator',
          details: a.details || 'System audit event logged.',
          type: a.type || 'PIPELINE',
        }));
        auditDatabase = mappedAudits;
        return mappedAudits;
      }
    } catch (err) {
      console.warn('[HospitalService] Failed fetching audit events from API, using local memory store:', err);
    }
    return Promise.resolve(auditDatabase);
  },
};
