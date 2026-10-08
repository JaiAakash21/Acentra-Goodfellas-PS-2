import { Evidence } from '../types/evidence';
import { initialMockTasks } from '../data/mockTasks';

export const evidenceService = {
  async getTaskEvidence(taskId: string): Promise<Evidence | null> {
    const task = initialMockTasks.find((t) => t.id === taskId);
    return Promise.resolve(task?.sourceEvidence || null);
  },
};
