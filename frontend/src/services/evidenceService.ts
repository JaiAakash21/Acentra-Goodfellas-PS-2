import { Evidence } from '../types/evidence';
import { taskService } from './taskService';

export const evidenceService = {
  async getTaskEvidence(taskId: string): Promise<Evidence | null> {
    const tasks = await taskService.getTasks();
    return tasks.find((t) => t.id === taskId)?.sourceEvidence || null;
  },
};
