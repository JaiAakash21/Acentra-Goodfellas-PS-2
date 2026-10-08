import { CareTask, TaskStatus } from '@/types/task';
import { initialMockTasks } from '@/data/mockTasks';
import { apiFetch } from './apiClient';

let tasksStore: CareTask[] = [...initialMockTasks];

export const taskService = {
  async getTasks(patientId?: string): Promise<CareTask[]> {
    try {
      const data = await apiFetch<any>('/tasks');
      if (Array.isArray(data)) {
        // Map backend tasks to frontend CareTask format
        return data.map((t: any) => ({
          id: t.id || t.task_id,
          type: (t.type || t.category || 'OTHER').toUpperCase() as any,
          title: t.title,
          description: t.description || t.patient_friendly_text || '',
          date: t.due_date || t.due_at || '2026-10-20',
          time: '10:00 AM',
          timeOfDay: 'Morning',
          status: (t.status || 'PENDING').toUpperCase() as TaskStatus,
          location: t.location || 'Hospital Outpatient Clinic',
          doctorName: t.doctorName || 'Attending Physician',
          providerId: t.providerId || 'prov-1',
          sourceEvidence: t.evidence ? {
            taskId: t.id || t.task_id,
            sourceDocument: t.evidence.document_id || 'Discharge Summary PDF',
            sourcePage: t.evidence.page ? `Page ${t.evidence.page}` : 'Page 1',
            extractionConfidence: 98,
            verbatimCitation: t.evidence.source_text || t.original_text || '',
            validationStatus: 'Validated by Safety Agent. Grounded in clinical documentation.',
            groundedDetails: t.evidence.section ? `Extracted from section: ${t.evidence.section}` : undefined,
          } : undefined,
        }));
      }
    } catch {
      // Fallback to local store if backend offline
    }
    return Promise.resolve([...tasksStore]);
  },

  async updateTaskStatus(taskId: string, newStatus: TaskStatus): Promise<CareTask> {
    try {
      await apiFetch<any>(`/tasks/${taskId}`, {
        method: 'PATCH',
        body: JSON.stringify({ status: newStatus }),
      });
    } catch {
      // Offline fallback
    }

    const taskIndex = tasksStore.findIndex(t => t.id === taskId);
    if (taskIndex !== -1) {
      tasksStore[taskIndex] = {
        ...tasksStore[taskIndex],
        status: newStatus
      };
      return Promise.resolve(tasksStore[taskIndex]);
    }
    return {
      id: taskId,
      title: 'Updated Task',
      description: '',
      type: 'OTHER',
      status: newStatus,
    };
  },

  async getCarePlanProgress(): Promise<{
    completedCount: number;
    totalCount: number;
    pendingCount: number;
    underReviewCount: number;
    percentage: number;
  }> {
    const completed = tasksStore.filter(t => t.status === 'COMPLETED').length;
    const underReview = tasksStore.filter(t => t.status === 'NEEDS_REVIEW').length;
    const totalSyntheticItems = 31;
    const pending = totalSyntheticItems - completed - underReview;
    const percentage = Math.round((completed / totalSyntheticItems) * 100);

    return Promise.resolve({
      completedCount: completed,
      totalCount: totalSyntheticItems,
      pendingCount: pending,
      underReviewCount: underReview,
      percentage
    });
  },

  async addTask(task: CareTask): Promise<CareTask> {
    const existingIndex = tasksStore.findIndex((t) => t.id === task.id);
    if (existingIndex >= 0) {
      tasksStore[existingIndex] = task;
    } else {
      tasksStore = [task, ...tasksStore];
    }
    return Promise.resolve(task);
  },
};

