import { CareTask } from './task';

export type CaseStatus = 'DRAFT' | 'PROCESSING' | 'NEEDS_REVIEW' | 'APPROVED' | 'PUBLISHED';

export type StepStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'NEEDS_REVIEW' | 'FAILED';

export interface AgentWorkflowStep {
  stepId: string;
  name: string;
  description: string;
  status: StepStatus;
  detail?: string;
}

export interface ReviewItem {
  id: string;
  caseId: string;
  taskId?: string;
  field: string;
  extractedText: string;
  confidence: number;
  rationale: string;
  pageNumber: string;
  status: 'PENDING' | 'RESOLVED' | 'REJECTED';
  resolvedText?: string;
  resolvedBy?: string;
}

export interface HospitalCase {
  id: string;
  patientId: string;
  patientName: string;
  diagnosis: string;
  caseType: 'Cardiology' | 'Orthopedics' | 'General Practice';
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
