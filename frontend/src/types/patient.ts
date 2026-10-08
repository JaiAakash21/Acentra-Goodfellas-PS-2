export interface Patient {
  id: string;
  name: string;
  patientPortalId?: string;
  dischargeDate: string;
  hospital: string;
  diagnosis: string;
  avatarUrl?: string;
  mrn?: string;
  condition?: string;
}
