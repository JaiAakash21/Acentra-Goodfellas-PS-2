import { Evidence } from './evidence';

export type TaskType = 
  | 'MEDICATION' 
  | 'APPOINTMENT' 
  | 'TEST' 
  | 'WOUND_CARE' 
  | 'WARNING' 
  | 'REFERRAL' 
  | 'PHYSIOTHERAPY';

export type TaskStatus = 'PENDING' | 'COMPLETED' | 'NEEDS_REVIEW';

export type TimeOfDay = 'Morning' | 'Afternoon' | 'Evening' | 'Night';

export interface CareTask {
  id: string;
  type: TaskType;
  title: string;
  description: string;
  date: string;
  time?: string;
  timeOfDay?: TimeOfDay;
  status: TaskStatus;
  frequency?: string;
  location?: string;
  doctorName?: string;
  sourceEvidence?: Evidence;
  providerId?: string;
  requiresReview?: boolean;
}
