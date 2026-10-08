import { TimelineEvent } from '@/types/timeline';

export const mockTimelineEvents: TimelineEvent[] = [
  {
    id: 'tl-1',
    date: '2026-10-08',
    title: 'Discharged',
    subtitle: 'Metro Apex Hospital',
    status: 'DISCHARGED',
    location: 'Metro Apex Hospital, Chennai',
    iconType: 'discharged'
  },
  {
    id: 'tl-2',
    date: '2026-10-10',
    title: 'Wound Dressing',
    subtitle: 'COMPLETED',
    status: 'COMPLETED',
    location: 'Home Care',
    iconType: 'wound'
  },
  {
    id: 'tl-3',
    date: '2026-10-15',
    title: 'CBC Blood Test',
    subtitle: 'COMPLETED',
    status: 'COMPLETED',
    location: 'Metro Diagnostics',
    iconType: 'test'
  },
  {
    id: 'tl-4',
    date: '2026-10-20',
    title: 'Cardiology Follow-up',
    subtitle: 'PENDING',
    status: 'PENDING',
    location: 'Apex Heart Centre',
    iconType: 'cardiology'
  },
  {
    id: 'tl-5',
    date: '2026-10-25',
    title: 'Physiotherapy',
    subtitle: 'PENDING',
    status: 'PENDING',
    location: 'Apex Rehab Centre',
    iconType: 'physio'
  }
];
