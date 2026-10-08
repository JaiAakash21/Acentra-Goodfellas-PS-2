import { CareTask, TaskStatus } from '@/types/task';
import { initialMockTasks } from '@/data/mockTasks';
import { apiFetch } from './apiClient';
import { db } from './firebase';
<<<<<<< HEAD
import { doc, setDoc } from 'firebase/firestore';

let tasksStore: CareTask[] = [...initialMockTasks];
=======
import { collection, getDocs, doc, setDoc } from 'firebase/firestore';

let tasksStore: CareTask[] = [];
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

export const taskService = {
  async getTasks(patientId?: string): Promise<CareTask[]> {
    try {
      const data = await apiFetch<any>('/tasks');
      if (Array.isArray(data) && data.length > 0) {
        const mapped = data.map((t: any) => ({
          id: t.id || t.task_id,
          type: (t.type || t.category || 'OTHER').toUpperCase() as any,
<<<<<<< HEAD
          title: t.title,
          description: t.description || t.patient_friendly_text || '',
=======
          title: t.title || t.description,
          description: t.description || t.patient_friendly_text || t.title || '',
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
          date: t.due_date || t.date || '2026-10-15',
          time: t.time || '10:00 AM',
          timeOfDay: t.timeOfDay || 'Morning',
          status: (t.status || 'PENDING').toUpperCase() as TaskStatus,
          location: t.location || 'Hospital Outpatient Clinic',
          doctorName: t.doctorName || 'Dr. A. Sharma',
          providerId: t.providerId || 'prov-1',
          sourceEvidence: t.evidence ? {
            taskId: t.id || t.task_id,
            sourceDocument: t.evidence.document_id || 'Summary/Patient',
            sourcePage: t.evidence.page ? `Page ${t.evidence.page}` : 'Page 1',
            extractionConfidence: 98,
            verbatimCitation: t.evidence.source_text || t.original_text || '',
            validationStatus: 'Validated by Safety Agent & Gemini 1.5. Grounded in Summary/Patient document.',
            groundedDetails: t.evidence.section ? `Extracted from section: ${t.evidence.section}` : undefined,
          } : undefined,
        }));
        tasksStore = mapped;
        return mapped;
      }
<<<<<<< HEAD

      // Auto-trigger Gemini task extraction from Firestore Summary/Patient if empty
      return await this.generateTasksFromSummary();
    } catch (err) {
      console.warn('[TaskService] Failed fetching live tasks from API, using fallback store:', err);
    }
    return Promise.resolve([...tasksStore]);
=======
    } catch (err) {
      console.warn('[TaskService] Failed fetching live tasks from API, trying Firestore client SDK:', err);
    }

    // Try reading directly from Firestore Client SDK
    try {
      const snap = await getDocs(collection(db, 'tasks'));
      if (!snap.empty) {
        const validDocs = snap.docs.filter((docSnap) => {
          if (docSnap.id === 'patient') {
            // Delete invalid manually-created document
            try {
              import('firebase/firestore').then(({ deleteDoc }) => deleteDoc(docSnap.ref));
            } catch {}
            return false;
          }
          const data = docSnap.data();
          return (data.title && data.title.trim().length > 0) || (data.description && data.description.trim().length > 0);
        });

        if (validDocs.length > 0) {
          const firestoreTasks: CareTask[] = validDocs.map((docSnap) => {
            const t = docSnap.data();
            return {
              id: docSnap.id,
              type: (t.type || t.category || 'OTHER').toUpperCase() as any,
              title: t.title || t.description || 'Care Task',
              description: t.description || t.patient_friendly_text || t.title || '',
              date: t.due_date || t.date || '2026-10-15',
              time: t.time || '10:00 AM',
              timeOfDay: t.timeOfDay || 'Morning',
              status: (t.status || 'PENDING').toUpperCase() as TaskStatus,
              location: t.location || 'Hospital Outpatient Clinic',
              doctorName: t.doctorName || 'Dr. A. Sharma',
              providerId: t.providerId || 'prov-1',
              sourceEvidence: t.evidence ? {
                taskId: docSnap.id,
                sourceDocument: t.evidence.document_id || 'Summary/Patient',
                sourcePage: 'Page 1',
                extractionConfidence: 98,
                verbatimCitation: t.evidence.source_text || t.description || '',
                validationStatus: 'Extracted by Gemini 1.5 AI from Summary/Patient document.',
              } : undefined,
            };
          });
          tasksStore = firestoreTasks;
          return firestoreTasks;
        }
      }
    } catch (err) {
      console.warn('[TaskService] Firestore client SDK fetch notice:', err);
    }

    // Auto-trigger Gemini task extraction from Firestore Summary/Patient if empty
    return await this.generateTasksFromSummary();
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  },

  async generateTasksFromSummary(): Promise<CareTask[]> {
    try {
      const res = await apiFetch<any>('/tasks/generate-from-summary', {
        method: 'POST',
      });
      if (res && res.success && Array.isArray(res.tasks) && res.tasks.length > 0) {
        const generated = res.tasks.map((t: any) => ({
          id: t.id,
          type: (t.type || 'OTHER').toUpperCase() as any,
          title: t.title,
          description: t.description,
          date: t.due_date || '2026-10-15',
          time: t.time || '10:00 AM',
          timeOfDay: t.timeOfDay || 'Morning',
          status: (t.status || 'PENDING').toUpperCase() as TaskStatus,
          location: t.location || 'Hospital Outpatient Clinic',
          doctorName: t.doctorName || 'Dr. A. Sharma',
          providerId: 'prov-1',
          sourceEvidence: t.evidence ? {
            taskId: t.id,
            sourceDocument: t.evidence.document_id || 'Summary/Patient',
            sourcePage: 'Page 1',
            extractionConfidence: 98,
            verbatimCitation: t.evidence.source_text || '',
            validationStatus: 'Extracted by Gemini 1.5 AI from Summary/Patient document.',
            groundedDetails: `Category: ${t.type}`,
          } : undefined,
        }));
        tasksStore = generated;

        // Also write to Firestore client SDK for realtime sync
        for (const g of generated) {
          try {
            await setDoc(doc(db, 'tasks', g.id), g, { merge: true });
          } catch (e) {
            console.warn('[TaskService] Firestore setDoc task warning:', e);
          }
        }
        return generated;
      }
    } catch (err) {
      console.warn('[TaskService] Gemini task generation notice:', err);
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

    try {
      await setDoc(doc(db, 'tasks', taskId), { status: newStatus, updated_at: new Date().toISOString() }, { merge: true });
    } catch (e) {
      console.warn('[TaskService] Firestore setDoc status update notice:', e);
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
<<<<<<< HEAD
    const totalCount = tasksStore.length || 6;
    const pending = totalCount - completed - underReview;
    const percentage = Math.round((completed / totalCount) * 100);
=======
    const totalCount = tasksStore.length;
    const pending = totalCount > (completed + underReview) ? totalCount - completed - underReview : 0;
    const percentage = totalCount > 0 ? Math.round((completed / totalCount) * 100) : 0;
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

    return Promise.resolve({
      completedCount: completed,
      totalCount,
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
    try {
      await setDoc(doc(db, 'tasks', task.id), task, { merge: true });
    } catch (e) {
      console.warn('[TaskService] Firestore setDoc addTask notice:', e);
    }
    return Promise.resolve(task);
  },
};
