import { Provider } from '@/types/provider';
import { mockProviders } from '@/data/mockProviders';
import { apiFetch } from './apiClient';

export const providerService = {
  async getProviderById(providerId: string): Promise<Provider | null> {
    try {
      const p = await apiFetch<any>(`/providers/${providerId}`);
      if (p) {
        return {
          id: p.id || p.provider_id,
          name: p.name,
          specialty: p.specialty,
          facility: p.organization || 'In-Network Clinic',
          location: p.address || 'Chennai',
          languages: p.languages || ['English', 'Tamil (தமிழ்)'],
          compatibility: 95,
          phone: p.phone || '+91 44 2836 7000',
          availability: 'Mon - Sat (10:00 AM - 04:00 PM)',
          disclaimer: 'Informational provider match only — not a guaranteed appointment booking.',
        };
      }
    } catch {
      // Fallback
    }
    const provider = mockProviders.find(p => p.id === providerId);
    return Promise.resolve(provider || mockProviders[0]);
  },

  async getProviders(): Promise<Provider[]> {
    try {
      const data = await apiFetch<any>('/providers');
      if (Array.isArray(data) && data.length > 0) {
        return data.map((p: any) => ({
          id: p.id || p.provider_id,
          name: p.name,
          specialty: p.specialty,
          facility: p.organization || 'In-Network Clinic',
          location: p.address || 'Chennai',
          languages: p.languages || ['English', 'Tamil (தமிழ்)'],
          compatibility: 95,
          phone: p.phone || '+91 44 2836 7000',
          availability: 'Mon - Sat (10:00 AM - 04:00 PM)',
          disclaimer: 'Informational provider match only — not a guaranteed appointment booking.',
        }));
      }
    } catch {
      // Fallback
    }
    return Promise.resolve(mockProviders);
  }
};
