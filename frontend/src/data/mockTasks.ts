import { CareTask } from '@/types/task';

<<<<<<< HEAD
export const initialMockTasks: CareTask[] = [
  {
    id: 'case001-1',
    type: 'APPOINTMENT',
    title: 'Cardiology Follow-up',
    description: 'Follow up with cardiology within 14 days.',
    date: '2026-10-22',
    time: '10:00 AM',
    timeOfDay: 'Morning',
    status: 'PENDING',
    location: 'To be determined',
    providerId: 'PROV-001',
    sourceEvidence: {
      taskId: 'case001-1',
      sourceDocument: 'case_001.txt',
      sourcePage: 'Page 1',
      extractionConfidence: 99,
      verbatimCitation: 'Follow up with cardiology within 14 days.',
      validationStatus: 'Safe: Target, Action, and Timing identified safely.'
    }
  },
  {
    id: 'case001-2',
    type: 'TEST',
    title: 'CBC Blood Test',
    description: 'CBC in 5 days.',
    date: '2026-10-13',
    time: '08:00 AM',
    timeOfDay: 'Morning',
    status: 'PENDING',
    location: 'To be determined',
    providerId: 'PROV-005',
    sourceEvidence: {
      taskId: 'case001-2',
      sourceDocument: 'case_001.txt',
      sourcePage: 'Page 1',
      extractionConfidence: 98,
      verbatimCitation: 'CBC in 5 days.',
      validationStatus: 'Safe: Actionable timing and test identified.'
    }
  },
  {
    id: 'case001-3',
    type: 'PHYSIOTHERAPY' as any,
    title: 'Arrange Physiotherapy',
    description: 'Arrange physiotherapy next week.',
    date: '2026-10-15',
    time: 'TBD',
    timeOfDay: 'Morning',
    status: 'NEEDS_REVIEW',
    location: 'Pending Review',
    sourceEvidence: {
      taskId: 'case001-3',
      sourceDocument: 'case_001.txt',
      sourcePage: 'Page 1',
      extractionConfidence: 95,
      verbatimCitation: 'Arrange physiotherapy next week.',
      validationStatus: 'Needs Review: Relative timing requires clarification for exact scheduling.'
    }
  },
  {
    id: 'case001-4',
    type: 'MEDICATION',
    title: 'Prescribed Medication',
    description: 'Continue prescribed medication.',
    date: '2026-10-08',
    time: 'TBD',
    timeOfDay: 'Morning',
    status: 'NEEDS_REVIEW',
    sourceEvidence: {
      taskId: 'case001-4',
      sourceDocument: 'case_001.txt',
      sourcePage: 'Page 1',
      extractionConfidence: 90,
      verbatimCitation: 'Continue prescribed medication.',
      validationStatus: 'Needs Review: Incomplete medication instruction (missing drug, dose, frequency).'
    }
  },
  {
    id: 'case001-5',
    type: 'OTHER', // Fallback type since WARNING isn't strictly in the CareTask types mapped typically
    title: 'Contact Care Team',
    description: 'If dizziness worsens, contact your care team immediately.',
    date: '2026-10-08',
    time: 'Immediate',
    timeOfDay: 'Morning',
    status: 'NEEDS_REVIEW',
    sourceEvidence: {
      taskId: 'case001-5',
      sourceDocument: 'case_001.txt',
      sourcePage: 'Page 1',
      extractionConfidence: 99,
      verbatimCitation: 'If dizziness worsens, contact your care team immediately.',
      validationStatus: 'Needs Review: Clinical symptom requiring triage.'
    }
  },
  {
    id: 'case001-6',
    type: 'MEDICATION',
    title: 'Previous Regimen',
    description: 'Continue previous regimen.',
    date: '2026-10-08',
    time: 'TBD',
    timeOfDay: 'Morning',
    status: 'NEEDS_REVIEW',
    sourceEvidence: {
      taskId: 'case001-6',
      sourceDocument: 'case_001.txt',
      sourcePage: 'Page 1',
      extractionConfidence: 85,
      verbatimCitation: 'Continue previous regimen.',
      validationStatus: 'Needs Review: Ambiguous instruction; missing specific regimen details.'
    }
  }
];
=======
export const initialMockTasks: CareTask[] = [];
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
