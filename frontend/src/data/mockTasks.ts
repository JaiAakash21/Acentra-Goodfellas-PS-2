import { CareTask } from '@/types/task';

export const initialMockTasks: CareTask[] = [
  {
    id: 'task-1',
    type: 'APPOINTMENT',
    title: 'Cardiology OPD Follow-up with Dr. S. Ranganathan',
    description: 'Clinical evaluation and ECG review post-PCI stent placement',
    date: '2026-10-20',
    time: '10:30 AM',
    timeOfDay: 'Morning',
    status: 'COMPLETED',
    location: 'Apex Heart Centre, Chennai',
    doctorName: 'Dr. S. Ranganathan',
    providerId: 'prov-1',
    sourceEvidence: {
      taskId: 'task-1',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 1',
      extractionConfidence: 98,
      verbatimCitation: 'Follow-up outpatient consultation with Dr. S. Ranganathan in Cardiology Clinic on 20 October 2026 at 10:30 AM.',
      validationStatus: 'Validated by Safety Agent. Grounded in clinical documentation.',
      groundedDetails: 'Extracted from section 4.2 Follow-Up Appointments.'
    }
  },
  {
    id: 'task-2',
    type: 'TEST',
    title: 'Complete Blood Count (CBC) Blood Test',
    description: 'Assess hemoglobin and platelet counts before antiplatelet maintenance titration',
    date: '2026-10-15',
    time: '08:30 AM',
    timeOfDay: 'Morning',
    status: 'COMPLETED',
    location: 'Metro Diagnostics, Chennai',
    providerId: 'prov-2',
    sourceEvidence: {
      taskId: 'task-2',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 2',
      extractionConfidence: 99,
      verbatimCitation: 'Order CBC blood work on 15 Oct 2026 prior to antiplatelet regimen review.',
      validationStatus: 'Validated by Safety Agent. Grounded in clinical documentation.'
    }
  },
  {
    id: 'task-3',
    type: 'WOUND_CARE',
    title: 'Inspect & Replace Groin Puncture Site Sterile Dressing',
    description: 'Inspect right femoral artery puncture site; change sterile gauze every 2 days',
    date: '2026-10-10',
    time: '09:00 AM',
    timeOfDay: 'Morning',
    status: 'PENDING',
    frequency: 'Every 2 days',
    location: 'Home Care',
    sourceEvidence: {
      taskId: 'task-3',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 2',
      extractionConfidence: 97,
      verbatimCitation: 'Inspect right femoral artery puncture site and change sterile gauze every 2 days for 10 days post-procedure.',
      validationStatus: 'Validated by Safety Agent. Grounded in clinical documentation.'
    }
  },
  {
    id: 'task-4',
    type: 'MEDICATION',
    title: 'Take prescribed medications',
    description: 'Take dual antiplatelet therapy as prescribed',
    date: '2026-10-08',
    time: '08:00 AM',
    timeOfDay: 'Morning',
    status: 'PENDING',
    frequency: '3 times daily',
    sourceEvidence: {
      taskId: 'task-4',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 3',
      extractionConfidence: 99,
      verbatimCitation: 'Discharge Rx: Aspirin 75mg qAM, Clopidogrel 75mg qAM, Atorvastatin 40mg qPM.',
      validationStatus: 'Validated by Safety Agent. Grounded in clinical documentation.'
    }
  },
  {
    id: 'task-5',
    type: 'PHYSIOTHERAPY',
    title: 'Post-Cardiac Rehabilitation Session',
    description: 'Guided light walking and cardiac recovery exercises',
    date: '2026-10-25',
    time: '11:00 AM',
    timeOfDay: 'Morning',
    status: 'PENDING',
    location: 'Apex Rehab Centre, Chennai',
    sourceEvidence: {
      taskId: 'task-5',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 4',
      extractionConfidence: 95,
      verbatimCitation: 'Initiate phase-1 cardiac rehabilitation on 25 Oct 2026.',
      validationStatus: 'Validated by Safety Agent.'
    }
  },
  // Today's granular checklist tasks for Oct 8 2026:
  {
    id: 'today-1',
    type: 'MEDICATION',
    title: 'Take Aspirin 75 mg',
    description: 'Oral antiplatelet tablet after breakfast',
    date: '2026-10-08',
    time: '08:00 AM',
    timeOfDay: 'Morning',
    status: 'COMPLETED',
    sourceEvidence: {
      taskId: 'today-1',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 3',
      extractionConfidence: 99,
      verbatimCitation: 'Tab. Aspirin 75mg once daily in morning post meals.'
    }
  },
  {
    id: 'today-2',
    type: 'MEDICATION',
    title: 'Take Clopidogrel 75 mg',
    description: 'Oral antiplatelet tablet after breakfast',
    date: '2026-10-08',
    time: '09:00 AM',
    timeOfDay: 'Morning',
    status: 'COMPLETED',
    sourceEvidence: {
      taskId: 'today-2',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 3',
      extractionConfidence: 99,
      verbatimCitation: 'Tab. Clopidogrel 75mg once daily morning.'
    }
  },
  {
    id: 'today-3',
    type: 'WOUND_CARE',
    title: 'Wound site inspection & dressing',
    description: 'Check femoral access site for redness or hematoma',
    date: '2026-10-08',
    time: '02:00 PM',
    timeOfDay: 'Afternoon',
    status: 'PENDING',
    sourceEvidence: {
      taskId: 'today-3',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 2',
      extractionConfidence: 98,
      verbatimCitation: 'Afternoon check of right groin site.'
    }
  },
  {
    id: 'today-4',
    type: 'MEDICATION',
    title: 'Take Atorvastatin 40 mg',
    description: 'Cholesterol management medication before bedtime',
    date: '2026-10-08',
    time: '08:00 PM',
    timeOfDay: 'Evening',
    status: 'COMPLETED',
    sourceEvidence: {
      taskId: 'today-4',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 3',
      extractionConfidence: 99,
      verbatimCitation: 'Tab. Atorvastatin 40mg once daily at night.'
    }
  },
  {
    id: 'today-5',
    type: 'MEDICATION',
    title: 'Take additional medication (if prescribed)',
    description: 'Bedtime care instruction as noted in discharge note',
    date: '2026-10-08',
    time: '10:00 PM',
    timeOfDay: 'Night',
    status: 'PENDING',
    sourceEvidence: {
      taskId: 'today-5',
      sourceDocument: 'Discharge Summary PDF',
      sourcePage: 'Page 3',
      extractionConfidence: 96,
      verbatimCitation: 'Bedtime medication check if needed.'
    }
  }
];
