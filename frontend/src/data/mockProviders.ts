import { Provider } from '@/types/provider';

export const mockProviders: Provider[] = [
  {
    id: 'prov-1',
    name: 'Dr. S. Ranganathan',
    specialty: 'Interventional Cardiology',
    facility: 'Apex Heart Centre',
    location: 'No. 42 Anna Salai, Chennai',
    languages: ['English', 'Tamil (தமிழ்)', 'Hindi (हिन्दी)'],
    compatibility: 100,
    phone: '+91 44 2836 7000',
    availability: 'Mon - Sat (10:00 AM - 04:00 PM)',
    disclaimer: 'Informational provider match only — not a guaranteed appointment booking or endorsement.'
  },
  {
    id: 'prov-2',
    name: 'Metro Diagnostics & PathLab',
    specialty: 'Clinical Hematology & Biochemistry',
    facility: 'Metro Diagnostics Centre',
    location: 'GST Road, Guindy, Chennai',
    languages: ['English', 'Tamil (தமிழ்)'],
    compatibility: 98,
    phone: '+91 44 4900 1122',
    availability: 'Open 24/7 (Home sample collection available)',
    disclaimer: 'Informational diagnostic centre listing — please verify test preparation instructions.'
  },
  {
    id: 'prov-3',
    name: 'Apollo Diagnostics',
    specialty: 'Pathology & Diagnostic Imaging',
    facility: 'Apollo Health Center',
    location: 'OMR Road, Chennai',
    languages: ['English', 'Tamil (தமிழ்)', 'Telugu (తెలుగు)'],
    compatibility: 95,
    phone: '+91 44 2433 1111',
    availability: 'Mon - Sun (07:00 AM - 09:00 PM)',
    disclaimer: 'Walk-ins accepted. Appointments recommended for imaging.'
  },
  {
    id: 'prov-4',
    name: 'HeartCare Clinic',
    specialty: 'Cardiology',
    facility: 'City Heart Care',
    location: 'T Nagar, Chennai',
    languages: ['English', 'Tamil (தமிழ்)'],
    compatibility: 92,
    phone: '+91 44 2333 4455',
    availability: 'Mon - Fri (09:00 AM - 06:00 PM)',
    disclaimer: 'Please bring discharge summary and previous ECG records.'
  }
];
