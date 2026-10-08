import { Provider } from '../types/provider';

export const mockProviders: Provider[] = [
  {
    id: 'prov-1',
    name: 'Dr. S. Ranganathan',
    specialty: 'Interventional Cardiology',
    facility: 'Apex Heart Centre / Apollo Hospital',
    location: 'No. 42 Anna Salai, Thousand Lights, Chennai',
    phone: '+91 44 2836 7000',
    availability: 'Mon - Sat (10:00 AM - 02:00 PM)',
    languages: ['English', 'Tamil (தமிழ்)', 'Hindi (हिन्दी)'],
    compatibility: 100,
    disclaimer: 'Informational provider match only — not an appointment booking or clinical recommendation.',
  },
  {
    id: 'prov-2',
    name: 'Metro Diagnostics Lab',
    specialty: 'Diagnostic Pathology & Biochemistry',
    facility: 'Metro Diagnostics Center',
    location: '12th Main Road, Anna Nagar, Chennai',
    phone: '+91 44 4500 1122',
    availability: 'Mon - Sun (07:00 AM - 08:00 PM)',
    languages: ['English', 'Tamil (தமிழ்)'],
    compatibility: 95,
    disclaimer: 'Informational diagnostic center locator — please call ahead for fasting instructions.',
  },
];
