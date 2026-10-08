import { TimelineEvent } from '../types/timeline';

export const mockTimelineEvents: TimelineEvent[] = [
  {
    id: 'timeline-1',
    date: '08 Oct 2026',
    title: 'Hospital Discharge & Home Transfer',
    description: 'Patient discharged post-successful PCI stent placement with stable vitals.',
    status: 'COMPLETED',
    location: 'Apollo Hospital, Chennai',
  },
  {
    id: 'timeline-2',
    date: '10 Oct 2026',
    title: 'Wound Dressing & Access Site Inspection',
    description: 'Sterile gauze replacement & femoral access site check.',
    status: 'PENDING',
    location: 'Home / Primary Health Centre',
  },
  {
    id: 'timeline-3',
    date: '15 Oct 2026',
    title: 'Fasting Lipid Panel & HbA1c Lab Draw',
    description: 'Venous blood draw for postoperative lipid & glycemic monitoring.',
    status: 'PENDING',
    location: 'Metro Diagnostics',
  },
  {
    id: 'timeline-4',
    date: '20 Oct 2026',
    title: 'Cardiology OPD Follow-up Visit',
    description: '12-lead ECG review and clinical evaluation with Dr. S. Ranganathan.',
    status: 'PENDING',
    location: 'Apollo Hospital Cardiology Clinic',
    providerName: 'Dr. S. Ranganathan',
  },
  {
    id: 'timeline-5',
    date: '08 Nov 2026',
    title: '1-Month Post-PCI Cardiac Rehabilitation Assessment',
    description: 'Exercise tolerance evaluation and lifestyle modification check.',
    status: 'PENDING',
    location: 'Cardiac Rehab Center',
  },
];
