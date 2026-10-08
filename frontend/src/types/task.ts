import { Evidence } from './evidence';

export type TaskType = 
  | 'APPOINTMENT' 
  | 'TEST' 
  | 'WOUND_CARE' 
  | 'MEDICATION' 
  | 'PHYSIOTHERAPY'
  | 'PHYSICAL_THERAPY' 
  | 'DIET' 
  | 'FOLLOW_UP' 
  | 'LIFESTYLE'
  | 'WARNING_SIGN'
  | 'OTHER'
  | (string & {});

export type TaskStatus = 'PENDING' | 'COMPLETED' | 'NEEDS_REVIEW' | 'IN_PROGRESS' | 'CANCELLED';

export type TimeOfDay = 'Morning' | 'Afternoon' | 'Evening' | 'Night' | string;

export interface CareTask {
  id: string;
  caseId?: string;
  patientId?: string;
  type: TaskType;
  title: string;
  description: string;
  date?: string;
  time?: string;
  timeOfDay?: TimeOfDay;
  status: TaskStatus;
  location?: string;
  doctorName?: string;
  providerId?: string;
  sourceEvidence?: Evidence;
  category?: string;
  requiresReview?: boolean;
  frequency?: string;
}
