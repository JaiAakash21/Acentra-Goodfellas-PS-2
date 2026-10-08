import { Provider } from '../types/provider';
import { mockProviders } from '../data/mockProviders';

export const providerService = {
  async getProviderById(providerId: string): Promise<Provider | null> {
    const provider = mockProviders.find((p) => p.id === providerId);
    return Promise.resolve(provider || null);
  },
};
