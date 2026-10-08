import { Patient } from '../types/patient';
import { mockPatient } from '../data/mockPatient';

export const patientService = {
  async getPatientProfile(patientId: string): Promise<Patient> {
    return Promise.resolve(mockPatient);
  },
};
