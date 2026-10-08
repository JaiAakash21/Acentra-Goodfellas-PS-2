import { CareTask, TaskStatus } from '@/types/task';
import { apiFetch } from './apiClient';

let tasksStore: CareTask[] = [];

function mapTask(t: any, id?: string): CareTask {
  const taskId = id || t.id || t.task_id;
  return {
    id: taskId,
    caseId: t.case_id || t.caseId,
    patientId: t.patient_id || t.patientId,
    type: (t.type || t.category || 'OTHER').toUpperCase(),
    title: t.title || t.description || '',
    description: t.description || t.patient_friendly_text || t.title || '',
    date: t.due_date || t.date,
    time: t.time,
    timeOfDay: t.timeOfDay,
    status: (t.status || 'PENDING').toUpperCase() as TaskStatus,
    location: t.location,
    doctorName: t.doctorName,
    providerId: t.providerId || t.provider_id,
    sourceEvidence: t.evidence
      ? {
          taskId,
          sourceDocument: t.evidence.document_id || '',
          sourcePage: t.evidence.page ? `Page ${t.evidence.page}` : '',
          extractionConfidence: t.evidence.confidence ?? t.confidence ?? 0,
          verbatimCitation: t.evidence.source_text || t.original_text || '',
          validationStatus: t.evidence.validation_status || '',
          groundedDetails: t.evidence.section ? `Extracted from section: ${t.evidence.section}` : undefined,
        }
      : undefined,
  };
}

export const taskService = {
  async getTasks(caseId?: string): Promise<CareTask[]> {
    try {
      const endpoint = caseId ? `/tasks?case_id=${encodeURIComponent(caseId)}` : '/tasks';
      const data = await apiFetch<any>(endpoint);
      if (Array.isArray(data)) {
        tasksStore = data.map((t: any) => mapTask(t));
        return [...tasksStore];
      }
    } catch (err) {
      console.warn('[TaskService] Failed fetching tasks from API; requesting generation:', err);
    }
    return await this.generateTasksFromSummary(undefined, caseId);
  },

  async generateTasksFromSummary(text?: string, caseId?: string): Promise<CareTask[]> {
    try {
      const res = await apiFetch<any>('/tasks/generate-from-summary', {
        method: 'POST',
        body: JSON.stringify({ text, case_id: caseId }),
      });
      if (res && res.success && Array.isArray(res.tasks)) {
        const generated: CareTask[] = res.tasks.map((t: any) => mapTask(t));
        tasksStore = generated;
        return generated;
      }
    } catch (err) {
      console.warn('[TaskService] Task generation notice:', err);
    }
    return [...tasksStore];
  },

  async updateTaskStatus(taskId: string, newStatus: TaskStatus): Promise<CareTask | null> {
    await apiFetch<any>(`/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: newStatus.toLowerCase() }),
    });

    const idx = tasksStore.findIndex((t) => t.id === taskId);
    if (idx === -1) return null;
    tasksStore[idx] = { ...tasksStore[idx], status: newStatus };
    return tasksStore[idx];
  },

  async getCarePlanProgress() {
    const completedCount = tasksStore.filter((t) => t.status === 'COMPLETED').length;
    const underReviewCount = tasksStore.filter((t) => t.status === 'NEEDS_REVIEW').length;
    const totalCount = tasksStore.length;
    return {
      completedCount,
      totalCount,
      pendingCount: totalCount - completedCount - underReviewCount,
      underReviewCount,
      percentage: totalCount ? Math.round((completedCount / totalCount) * 100) : 0,
    };
  },

  async addTask(task: CareTask): Promise<CareTask> {
    const i = tasksStore.findIndex((t) => t.id === task.id);
    if (i >= 0) tasksStore[i] = task;
    else tasksStore = [task, ...tasksStore];
    if (!task.caseId) throw new Error('A case is required to create a task.');
    await apiFetch(`/cases/${task.caseId}/tasks`, {
      method: 'POST',
      body: JSON.stringify({
        title: task.title,
        description: task.description,
        category: task.category || task.type,
        due_date: task.date,
        requires_human_review: false,
        is_clinical: true,
      }),
    });
    return task;
  },
};
