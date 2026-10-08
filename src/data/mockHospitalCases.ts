import { HospitalCase, AgentWorkflowStep, AuditEvent } from '../types/hospital';

export const initialWorkflowSteps: AgentWorkflowStep[] = [
  {
    stepId: 'step-1',
    name: 'Document Ingestion & OCR Preprocessing',
    description: 'Extracting clean plain text and structural tokens from uploaded PDF document.',
    status: 'COMPLETED',
    detail: 'Extracted 1,420 words across 3 pages with 99.4% OCR fidelity.',
  },
  {
    stepId: 'step-2',
    name: 'AI Extraction Agent',
    description: 'Parsing appointments, diagnostic tests, medications, care instructions, and warning signs.',
    status: 'COMPLETED',
    detail: 'Identified 5 appointments, 3 lab tests, 4 medications, and 5 emergency warning signs.',
  },
  {
    stepId: 'step-3',
    name: 'Validation & Completeness Agent',
    description: 'Validating date formats, provider names, clinical frequencies, and required fields.',
    status: 'COMPLETED',
    detail: 'All extracted items validated against clinical schema constraints.',
  },
  {
    stepId: 'step-4',
    name: 'Clinical Safety Agent',
    description: 'Evaluating instructions for clinical ambiguity, medication safety, and emergency criteria.',
    status: 'COMPLETED',
    detail: 'Verified zero unauthorized diagnostic/treatment recommendations.',
  },
  {
    stepId: 'step-5',
    name: 'Follow-up Coordinator Agent',
    description: 'Constructing chronological patient recovery timeline and daily task schedules.',
    status: 'COMPLETED',
    detail: 'Timeline generated spanning Oct 08 to Nov 08 2026.',
  },
  {
    stepId: 'step-6',
    name: 'Human Review Routing',
    description: 'Escalating ambiguous or sensitive clinical items to human care coordinator.',
    status: 'COMPLETED',
    detail: 'No pending critical review items flagged.',
  },
  {
    stepId: 'step-7',
    name: 'Follow-up Plan Generation',
    description: 'Finalizing evidence-linked care plan ready for coordinator approval & publication.',
    status: 'COMPLETED',
    detail: 'Plan formatted and ready for publication.',
  },
];

export const mockHospitalCases: HospitalCase[] = [
  {
    id: 'case-001',
    patientId: 'SYN-PAT-001',
    patientName: 'Rajesh Kumar',
    diagnosis: 'Acute Coronary Syndrome — Post-PCI with Drug-Eluting Stent (DES)',
    caseType: 'Cardiology',
    dischargeDate: '08 Oct 2026',
    hospitalName: 'Apollo Multi-Specialty Hospital, Chennai',
    fileName: 'patient_001_discharge_summary.pdf',
    rawSummaryText: `DISCHARGE SUMMARY & CLINICAL INSTRUCTIONS
Patient Name: Rajesh Kumar | DOB: 14/05/1974 | MRN: SYN-PAT-001
Admit Date: 04 Oct 2026 | Discharge Date: 08 Oct 2026
Primary Diagnosis: Acute Coronary Syndrome (STEMI) s/p Percutaneous Coronary Intervention (PCI) to LAD with Drug-Eluting Stent.

DISCHARGE MEDICATIONS & SCHEDULE:
1. Tab. Aspirin 75 mg OD post breakfast (Continue 12 months).
2. Tab. Ticagrelor 90 mg BID after meals (Continue 12 months).
3. Tab. Atorvastatin 80 mg HS post dinner.
4. Tab. Metoprolol Succinate ER 25 mg OD bedtime.

FOLLOW-UP APPOINTMENTS & LABS:
- Outpatient Cardiology Consultation with Dr. S. Ranganathan in Cardiology OPD Room 302 on 20 October 2026 at 10:30 AM.
- Fasting Blood Glucose and Lipid Profile lab draw at accredited diagnostic laboratory on 15 October 2026 at 08:00 AM.
- Groin puncture access site inspection and sterile gauze change every 48 hours.

EMERGENCY WARNING SIGNS:
Seek immediate emergency care (Dial 108/112) if experiencing:
- Recurrent chest pain, heaviness, or radiation to left arm/jaw.
- Sudden onset shortness of breath or resting dyspnea.
- Active bleeding, expanding swelling, or hematoma at right femoral artery access site.
- High fever (> 100.4°F / 38°C) or severe localized wound site redness.`,
    status: 'APPROVED',
    tasks: [],
    reviewItems: [],
    workflowSteps: [...initialWorkflowSteps],
    updatedAt: '2026-10-08T14:30:00Z',
  },
  {
    id: 'case-002',
    patientId: 'SYN-PAT-002',
    patientName: 'Anitha Ramesh',
    diagnosis: 'Right Total Knee Arthroplasty (TKA)',
    caseType: 'Orthopedics',
    dischargeDate: '07 Oct 2026',
    hospitalName: 'Apollo Multi-Specialty Hospital, Chennai',
    fileName: 'anitha_ramesh_ortho_summary.pdf',
    rawSummaryText: `DISCHARGE SUMMARY — ORTHOPEDIC SURGERY
Patient: Anitha Ramesh | ID: SYN-PAT-002 | Discharge: 07 Oct 2026
Diagnosis: Right Knee Osteoarthritis s/p Uncomplicated Total Knee Replacement.

POST-OPERATIVE INSTRUCTIONS & PHYSIOTHERAPY:
- Outpatient Orthopedic Follow-up with Dr. K. Varma on 22 October 2026 at 11:00 AM.
- Daily quadriceps isometric exercises and passive knee flexion protocol twice daily.
- Surgical incision dressing check on 12 October 2026 at primary health clinic.
- Tab. Paracetamol 650 mg TID as needed for surgical site pain.
- Tab. Enoxaparin 40 mg SC daily for DVT prophylaxis x 14 days.`,
    status: 'NEEDS_REVIEW',
    tasks: [],
    reviewItems: [
      {
        id: 'rev-002',
        caseId: 'case-002',
        patientId: 'SYN-PAT-002',
        patientName: 'Anitha Ramesh',
        field: 'Outpatient Follow-up Appointment Date',
        taskType: 'APPOINTMENT',
        priority: 'MEDIUM',
        issueSummary: 'Missing explicit calendar date & room number for Orthopedics consultation',
        extractedText: 'Follow-up with Dr. K. Varma in orthopedic OPD next fortnight.',
        aiConfidence: 68,
        confidence: 68,
        confidenceThreshold: 70,
        reasonForReview: 'Exact calendar date and room appointment time omitted in summary narrative.',
        rationale: 'Exact calendar date and room appointment time omitted in summary narrative.',
        detectedRisk: 'Patient may miss post-op knee joint evaluation if exact appointment date is unconfirmed.',
        sourceDocument: 'anitha_ramesh_ortho_summary.pdf',
        sourcePage: 'Page 1',
        sourceSection: 'POST-OPERATIVE INSTRUCTIONS & PHYSIOTHERAPY',
        verbatimCitation: 'Outpatient Orthopedic Follow-up with Dr. K. Varma in orthopedic OPD next fortnight.',
        extractionTimestamp: '2026-10-08T15:10:05Z',
        status: 'NEEDS_REVIEW',
        auditHistory: [],
      },
    ],
    workflowSteps: initialWorkflowSteps.map((step) =>
      step.stepId === 'step-6'
        ? { ...step, status: 'NEEDS_REVIEW', detail: '1 item flagged for coordinator review.' }
        : step
    ),
    updatedAt: '2026-10-08T15:10:00Z',
  },
  {
    id: 'case-003',
    patientId: 'SYN-PAT-003',
    patientName: 'Suresh Nair',
    diagnosis: 'Decompensated Heart Failure & Type 2 Diabetes',
    caseType: 'General Practice',
    dischargeDate: '06 Oct 2026',
    hospitalName: 'Apollo Multi-Specialty Hospital, Chennai',
    fileName: 'suresh_nair_heart_failure.pdf',
    rawSummaryText: `DISCHARGE SUMMARY — INTERNAL MEDICINE
Patient: Suresh Nair | ID: SYN-PAT-003 | Discharge: 06 Oct 2026
Diagnosis: Acute Decompensated Heart Failure (HFrEF EF 35%), Type 2 Diabetes Mellitus.

CRITICAL INSTRUCTIONS & FLUID RESTRICTION:
- Daily morning weight logging before breakfast. Contact clinic if weight increases > 2 kg in 48 hours.
- Strict 1.5 Liter daily fluid restriction protocol.
- Nephrology / Cardiology joint consultation on 18 October 2026 at 02:30 PM.
- Serum Electrolytes & Renal Function Test on 14 October 2026.`,
    status: 'PROCESSING',
    tasks: [],
    reviewItems: [],
    workflowSteps: initialWorkflowSteps.map((step) =>
      step.stepId === 'step-2' ? { ...step, status: 'RUNNING' } : step
    ),
    updatedAt: '2026-10-08T15:45:00Z',
  },
];

export const initialAuditEvents: AuditEvent[] = [
  {
    id: 'audit-1',
    timestamp: '16:20:12',
    caseId: 'case-001',
    patientName: 'Rajesh Kumar',
    action: 'Follow-up plan approved & published',
    performedBy: 'Dr. A. Sharma (Care Coordinator)',
    details: 'Published 31 verified action items to Patient Portal (SYN-PAT-001).',
    type: 'PUBLISH',
  },
  {
    id: 'audit-2',
    timestamp: '16:18:05',
    caseId: 'case-001',
    patientName: 'Rajesh Kumar',
    action: 'Clinical Safety Agent validation completed',
    performedBy: 'Safety Agent v2.4',
    details: '0 critical safety violations found. Verbatim citations grounded.',
    type: 'PIPELINE',
  },
  {
    id: 'audit-3',
    timestamp: '16:15:30',
    caseId: 'case-001',
    patientName: 'Rajesh Kumar',
    action: 'Discharge summary PDF processed',
    performedBy: 'OCR Agent v1.2',
    details: 'Parsed patient_001_discharge_summary.pdf (3 pages, 1,420 words).',
    type: 'PIPELINE',
  },
];
