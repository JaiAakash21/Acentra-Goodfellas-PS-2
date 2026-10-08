import { TaskStatus } from './task';

export interface TimelineEvent {
  id: string;
  date: string;
  title: string;
  description: string;
  status: TaskStatus;
  location?: string;
  providerName?: string;
}
