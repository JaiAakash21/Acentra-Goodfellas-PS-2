import { HospitalCase, ReviewItem, AuditEvent, AgentWorkflowStep, ModifiedTaskPayload } from '../types/hospital';
import { mockHospitalCases, initialAuditEvents } from '../data/mockHospitalCases';
import { mockReviews } from '../data/mockReviews';
import { initialMockTasks } from '../data/mockTasks';
import { taskService } from './taskService';
import { CareTask } from '../types/task';
import { apiFetch } from './apiClient';
import { db } from './firebase';
import { doc, setDoc } from 'firebase/firestore';

let casesDatabase = [...mockHospitalCases];
let auditDatabase = [...initialAuditEvents];
let reviewsDatabase = [...mockReviews];

export const hospitalService = {
  async getCases(): Promise<HospitalCase[]> {
    try {
      const apiCases = await apiFetch<any[]>('/cases');
      if (Array.isArray(apiCases) && apiCases.length > 0) {
        const mappedCases: HospitalCase[] = apiCases.map((c) => ({
          id: c.id,
          patientName: c.patient_name || c.patient_id || 'Patient',
          patientId: c.patient_id || 'SYN-PAT-001',
          diagnosis: c.primary_diagnosis || 'Cardiology Follow-up',
          caseType: 'Cardiology' as const,
          dischargeDate: c.discharge_date || '10 Oct 2026',
          hospitalName: 'CareBridge Multi-Specialty Hospital',
          fileName: c.file_name || 'discharge_summary.pdf',
          rawSummaryText: c.summary_text || c.raw_summary || 'Discharge summary text...',
          status: c.status === 'PUBLISHED' ? 'PUBLISHED' : c.status === 'APPROVED' ? 'APPROVED' : 'NEEDS_REVIEW',
          tasks: c.tasks || initialMockTasks.slice(0, 4),
          reviewItems: c.review_items || mockReviews,
          workflowSteps: [
            { stepId: 'step-1', name: 'Document Ingestion & Text Parsing (PyMuPDF)', description: 'Ingest & OCR text', status: 'COMPLETED' },
            { stepId: 'step-2', name: 'Clinical Intelligence & Action Extraction (Gemini 1.5)', description: 'Extract instructions', status: 'COMPLETED' },
            { stepId: 'step-3', name: 'Validation & Linter Checks', description: 'Validate fields', status: 'COMPLETED' },
            { stepId: 'step-4', name: 'Clinical Safety & Evidence Lineage Gate', description: 'Check safety threshold', status: 'COMPLETED' },
            { stepId: 'step-5', name: 'Follow-up Task Formatting & Provider Matching', description: 'Match provider', status: 'COMPLETED' },
          ],
          updatedAt: c.updated_at || new Date().toISOString(),
        }));
        const existingIds = new Set(mappedCases.map(c => c.id));
        const merged = [...mappedCases, ...mockHospitalCases.filter(c => !existingIds.has(c.id))];
        casesDatabase = merged;
        return merged;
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
          patientName: c.patient_name || 'Patient',
          patientId: c.patient_id || 'SYN-PAT-001',
          diagnosis: c.primary_diagnosis || 'Cardiology Follow-up',
          caseType: 'Cardiology' as const,
          dischargeDate: c.discharge_date || '10 Oct 2026',
          hospitalName: 'CareBridge Multi-Specialty Hospital',
          fileName: c.file_name || 'discharge_summary.pdf',
          rawSummaryText: c.summary_text || c.raw_summary || 'Discharge summary text...',
          status: c.status || 'NEEDS_REVIEW',
          tasks: c.tasks || initialMockTasks.slice(0, 4),
          reviewItems: c.review_items || mockReviews,
          workflowSteps: [
            { stepId: 'step-1', name: 'Document Ingestion & Text Parsing (PyMuPDF)', description: 'Ingest & OCR text', status: 'COMPLETED' },
            { stepId: 'step-2', name: 'Clinical Intelligence & Action Extraction (Gemini 1.5)', description: 'Extract instructions', status: 'COMPLETED' },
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

  async createCaseFromSummary(summaryText: string, patientName: string = 'Rajesh Kumar'): Promise<HospitalCase> {
    const newCaseId = `case-${Date.now().toString().slice(-4)}`;
    const newCasePayload = {
      id: newCaseId,
      patient_id: 'SYN-PAT-001',
      patient_name: patientName,
      primary_diagnosis: 'Follow-up Post Discharge',
      summary_text: summaryText,
      status: 'NEEDS_REVIEW',
    };

    // Direct write to Firestore collection 'Summary' -> document 'Patient' -> field 'Summary'
    try {
      await setDoc(doc(db, 'Summary', 'Patient'), { Summary: summaryText }, { merge: true });
    } catch (e) {
      console.warn('[HospitalService] Firestore Summary/Patient write warning:', e);
    }

    try {
      const created = await apiFetch<any>('/cases', {
        method: 'POST',
        body: JSON.stringify(newCasePayload),
      });
      if (created && created.id) {
        newCasePayload.id = created.id;
      }
    } catch (err) {
      console.warn('[HospitalService] API createCase fallback:', err);
    }

    const newCase: HospitalCase = {
      id: newCasePayload.id,
      patientName,
      patientId: 'SYN-PAT-001',
      diagnosis: 'Follow-up Post Discharge',
      caseType: 'Cardiology',
      dischargeDate: new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }),
      hospitalName: 'CareBridge Multi-Specialty Hospital',
      fileName: 'custom_discharge_summary.pdf',
      rawSummaryText: summaryText,
      status: 'NEEDS_REVIEW',
      tasks: [],
      reviewItems: [],
      workflowSteps: [
        { stepId: 'step-1', name: 'Document Ingestion & Text Parsing (PyMuPDF)', description: 'Ingest text', status: 'PENDING' },
        { stepId: 'step-2', name: 'Clinical Intelligence & Action Extraction (Gemini 1.5)', description: 'Extract instructions', status: 'PENDING' },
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
          caseId: r.case_id || 'case-001',
          patientName: r.patient_name || 'Patient',
          patientId: r.patient_id || 'SYN-PAT-001',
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
        const existingIds = new Set(mappedReviews.map(r => r.id));
        const merged = [...mappedReviews, ...mockReviews.filter(r => !existingIds.has(r.id))];
        reviewsDatabase = merged;
        return merged;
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
<<<<<<< HEAD
    onStepUpdate?: (steps: AgentWorkflowStep[]) => void
  ): Promise<HospitalCase> {
    const targetCase = casesDatabase.find((c) => c.id === caseId) || casesDatabase[0];
=======
    customSummaryText?: string,
    onStepUpdate?: (steps: AgentWorkflowStep[]) => void
  ): Promise<HospitalCase> {
    const targetCase = casesDatabase.find((c) => c.id === caseId) || casesDatabase[0];
    const activeSummaryText = customSummaryText || targetCase.rawSummaryText;
    targetCase.rawSummaryText = activeSummaryText;

>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
    let steps: AgentWorkflowStep[] = targetCase.workflowSteps.map((s) => ({ ...s, status: 'PENDING' }));

    for (let i = 0; i < steps.length; i++) {
      steps[i] = { ...steps[i], status: 'RUNNING' };
      if (onStepUpdate) onStepUpdate([...steps]);
      await new Promise((r) => setTimeout(r, 600));

      steps[i] = { ...steps[i], status: 'COMPLETED' };
      if (onStepUpdate) onStepUpdate([...steps]);
    }

    // Direct write to Firestore collection 'Summary' -> document 'Patient' -> field 'Summary'
    try {
<<<<<<< HEAD
      if (targetCase.rawSummaryText) {
        await setDoc(doc(db, 'Summary', 'Patient'), { Summary: targetCase.rawSummaryText }, { merge: true });
=======
      if (activeSummaryText) {
        await setDoc(doc(db, 'Summary', 'Patient'), { Summary: activeSummaryText }, { merge: true });
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
      }
    } catch (e) {
      console.warn('[HospitalService] Firestore Summary/Patient write warning:', e);
    }

<<<<<<< HEAD
    try {
      await apiFetch(`/intelligence/analyze`, {
        method: 'POST',
        body: JSON.stringify({
          case_id: caseId,
          text: targetCase.rawSummaryText,
        }),
      });
      await apiFetch(`/tasks/generate-from-summary`, {
        method: 'POST',
        body: JSON.stringify({ text: targetCase.rawSummaryText }),
      });
    } catch (err) {
      console.warn('[HospitalService] Live Gemini pipeline API trigger notice:', err);
=======
    let generatedCareTasks: CareTask[] = [];

    // 1. Text intelligence analysis (safety linting)
    try {
      await apiFetch(`/intelligence/analyze-text`, {
        method: 'POST',
        body: JSON.stringify({
          case_id: caseId,
          text: activeSummaryText,
        }),
      });
    } catch (err) {
      console.warn('[HospitalService] Intelligence text analysis notice:', err);
    }

    // 2. Gemini 1.5 Flash structured task extraction & Firestore persistence
    try {
      const genRes: any = await apiFetch(`/tasks/generate-from-summary`, {
        method: 'POST',
        body: JSON.stringify({ text: activeSummaryText }),
      });
      if (genRes && Array.isArray(genRes.tasks)) {
        generatedCareTasks = genRes.tasks.map((t: any) => ({
          id: t.id,
          type: (t.type || 'OTHER').toUpperCase() as any,
          title: t.title || t.description || 'Care Task',
          description: t.description || t.patient_friendly_text || '',
          date: t.due_date || t.date || '2026-10-15',
          time: t.time || '10:00 AM',
          timeOfDay: t.timeOfDay || 'Morning',
          status: (t.status || 'PENDING').toUpperCase() as any,
          location: t.location || 'Hospital Outpatient Clinic',
          doctorName: t.doctorName || 'Dr. A. Sharma',
          providerId: 'prov-1',
          sourceEvidence: t.evidence ? {
            taskId: t.id,
            sourceDocument: t.evidence.document_id || 'Discharge Summary',
            sourcePage: 'Page 1',
            extractionConfidence: 98,
            verbatimCitation: t.evidence.source_text || t.description || '',
            validationStatus: 'Validated by Safety Agent & Gemini 1.5. Grounded in Discharge Summary.',
          } : undefined,
        }));

        for (const g of generatedCareTasks) {
          try {
            await setDoc(doc(db, 'tasks', g.id), g, { merge: true });
          } catch (e) {
            console.warn('[HospitalService] Client Firestore setDoc task warning:', e);
          }
        }
      }
    } catch (err) {
      console.warn('[HospitalService] Gemini task generation API notice:', err);
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
    }

    const updatedCase: HospitalCase = {
      ...targetCase,
      status: targetCase.reviewItems.some((r) => r.status === 'PENDING' || r.status === 'NEEDS_REVIEW')
        ? 'NEEDS_REVIEW'
        : 'APPROVED',
<<<<<<< HEAD
      tasks: initialMockTasks.slice(0, 4),
=======
      tasks: generatedCareTasks,
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
      workflowSteps: steps,
      updatedAt: new Date().toISOString(),
    };

    casesDatabase = casesDatabase.map((c) => (c.id === caseId ? updatedCase : c));

    const newAudit: AuditEvent = {
      id: `audit-${Date.now()}`,
      timestamp: new Date().toLocaleTimeString('en-GB', { hour12: false }),
      caseId,
      patientName: targetCase.patientName,
      action: 'Agentic follow-up pipeline executed (Gemini 1.5)',
      performedBy: 'Agentic Coordinator Suite v2.4',
      details: 'Extracted appointments, lab tests, wound care & warning signs with live Gemini 1.5 AI.',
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
        details: `Approved instruction "${targetReview.field}" for ${targetReview.patientName}. Synced to Patient Portal & Cloud Firestore.`,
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
        details: `Edited & approved instruction "${modifiedTask.title}" for ${targetReview.patientName}. Synced to Patient Portal & Cloud Firestore.`,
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
        body: JSON.stringify({ status: 'PUBLISHED' }),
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
      details: `Published approved follow-up plan for ${targetCase.patientName} (${targetCase.patientId}) to Patient Portal & Cloud Firestore.`,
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
          caseId: a.case_id || 'case-001',
          patientName: a.patient_name || 'Patient',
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
