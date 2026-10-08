import { Patient } from '@/types/patient';
import { apiFetch } from './apiClient';

export const patientService = {
  /** Builds the patient profile from the backend case record. Returns null when no case exists yet. */
  async getPatientProfile(_patientId?: string): Promise<Patient | null> {
    try {
      const cases = await apiFetch<any[]>('/cases');
      const c = Array.isArray(cases) ? cases[0] : null;
      if (!c) return null;
      return {
        id: c.patient_id,
        caseId: c.id,
        name: c.patient_name || c.patient_id,
        patientPortalId: c.patient_id,
        dischargeDate: c.discharge_date || '',
        hospital: c.hospital_name || '',
        diagnosis: c.primary_diagnosis || '',
        avatarUrl: c.avatar_url,
      };
    } catch (err) {
      console.warn('[PatientService] Failed fetching patient profile:', err);
      return null;
    }
  },
};
