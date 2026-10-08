import { TimelineEvent } from '@/types/timeline';

export const mockTimelineEvents: TimelineEvent[] = [
  {
    id: 'tl-1',
    date: '2026-10-08T09:00:00Z',
    title: 'Discharged',
    subtitle: 'Asteria General Hospital',
    status: 'DISCHARGED',
    location: 'Asteria General Hospital',
    iconType: 'discharged'
  },
  {
    id: 'tl-2',
    date: '2026-10-13T08:00:00Z',
    title: 'CBC Blood Test',
    subtitle: 'PENDING',
    status: 'PENDING',
    location: 'To be determined',
    iconType: 'test'
  },
  {
    id: 'tl-3',
    date: '2026-10-22T10:00:00Z',
    title: 'Cardiology Follow-up',
    subtitle: 'PENDING',
    status: 'PENDING',
    location: 'To be determined',
    iconType: 'cardiology'
  }
];
