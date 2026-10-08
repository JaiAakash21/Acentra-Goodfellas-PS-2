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
  }
];
