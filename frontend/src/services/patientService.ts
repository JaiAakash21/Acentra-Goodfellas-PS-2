import { Patient } from '@/types/patient';
import { mockPatient } from '@/data/mockPatient';

export const patientService = {
  async getPatientProfile(patientId: string): Promise<Patient> {
    // Simulated async API call
    return Promise.resolve(mockPatient);
  }
};
