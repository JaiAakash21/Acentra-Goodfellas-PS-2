import { Provider } from '@/types/provider';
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
          facility: p.organization || '',
          location: p.address || p.city || '',
          languages: p.languages || [],
          compatibility: p.compatibility ?? 0,
          phone: p.phone || '',
          availability: p.availability || '',
          disclaimer: 'Informational provider match only — not a guaranteed appointment booking.',
        };
      }
    } catch {
      // Fallback
    }
    return null;
  },

  async getProviders(): Promise<Provider[]> {
    try {
      const data = await apiFetch<any>('/providers');
      if (Array.isArray(data) && data.length > 0) {
        return data.map((p: any) => ({
          id: p.id || p.provider_id,
          name: p.name,
          specialty: p.specialty,
          facility: p.organization || '',
          location: p.address || p.city || '',
          languages: p.languages || [],
          compatibility: p.compatibility ?? 0,
          phone: p.phone || '',
          availability: p.availability || '',
          disclaimer: 'Informational provider match only — not a guaranteed appointment booking.',
        }));
      }
    } catch {
      // Fallback
    }
    return [];
  }
};
