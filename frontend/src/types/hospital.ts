import { CareTask } from './task';

export type CaseStatus = 'DRAFT' | 'PROCESSING' | 'NEEDS_REVIEW' | 'APPROVED' | 'PUBLISHED';

export type StepStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'NEEDS_REVIEW' | 'FAILED';

export type ReviewStatus = 'PENDING' | 'NEEDS_REVIEW' | 'IN_REVIEW' | 'APPROVED' | 'EDITED' | 'REJECTED';

export type ReviewPriority = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export type TaskCategory = 'MEDICATION' | 'APPOINTMENT' | 'TEST' | 'WARNING' | 'WOUND_CARE' | 'DIET' | 'REHABILITATION';

export interface AuditHistoryEvent {
  id: string;
  timestamp: string;
  event: string;
  actor: string;
  details: string;
}

export interface ModifiedTaskPayload {
  title: string;
  description: string;
  date: string;
  time: string;
  frequency: string;
  priority: ReviewPriority;
  taskType: TaskCategory;
  notes?: string;
}

export interface ReviewItem {
  id: string;
  caseId: string;
  patientId: string;
  patientName: string;
  patientAge?: number;
  patientGender?: string;
  dischargeDate?: string;
  caseType?: string;
  taskId?: string;

  // Review Attributes
  field: string;
  taskType: TaskCategory;
  priority: ReviewPriority;
  issueSummary: string;
  extractedText: string;
  aiConfidence: number; // Extraction confidence e.g. 62
  confidence?: number; // Alias for backward compatibility
  confidenceThreshold: number; // e.g. 70
  reasonForReview: string;
  rationale?: string; // Alias for backward compatibility
  detectedRisk: string;

  // Source Evidence
  sourceDocument: string;
  sourcePage: string;
  sourceSection: string;
  verbatimCitation: string;
  highlightedText?: string;
  extractionTimestamp: string;

  // Status & Reviewer Actions
  status: ReviewStatus;
  resolvedText?: string;
  resolvedBy?: string;
  resolvedAt?: string;
  reviewerNotes?: string;
  rejectionReason?: string;
  modifiedTask?: ModifiedTaskPayload;

  // Audit History
  auditHistory: AuditHistoryEvent[];
}

export interface AgentWorkflowStep {
  stepId: string;
  name: string;
  description: string;
  status: StepStatus;
  detail?: string;
}

export interface HospitalCase {
  id: string;
  patientId: string;
  patientName: string;
  diagnosis: string;
  caseType: 'Cardiology' | 'Orthopedics' | 'General Practice' | 'Neurology';
  dischargeDate: string;
  hospitalName: string;
  fileName: string;
  rawSummaryText: string;
  status: CaseStatus;
  tasks: CareTask[];
  reviewItems: ReviewItem[];
  workflowSteps: AgentWorkflowStep[];
  updatedAt: string;
}

export interface AuditEvent {
  id: string;
  timestamp: string;
  caseId: string;
  patientName: string;
  action: string;
  performedBy: string;
  details: string;
  type: 'PIPELINE' | 'REVIEW' | 'APPROVAL' | 'PUBLISH';
}
