import { TimelineEvent } from '@/types/timeline';

export const mockTimelineEvents: TimelineEvent[] = [
  {
    id: 'tl-1',
<<<<<<< HEAD
    date: '2026-10-08T09:00:00Z',
    title: 'Discharged',
    subtitle: 'Asteria General Hospital',
    status: 'DISCHARGED',
    location: 'Asteria General Hospital',
=======
    date: '2026-10-08',
    title: 'Discharged',
    subtitle: 'Metro Apex Hospital',
    status: 'DISCHARGED',
    location: 'Metro Apex Hospital, Chennai',
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
    iconType: 'discharged'
  },
  {
    id: 'tl-2',
<<<<<<< HEAD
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
=======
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
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  }
];
