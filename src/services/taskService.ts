import { CareTask, TaskStatus } from '../types/task';
import { initialMockTasks } from '../data/mockTasks';

let tasksDatabase = [...initialMockTasks];

export const taskService = {
  async getTasks(patientId: string): Promise<CareTask[]> {
    return Promise.resolve(tasksDatabase);
  },

  async updateTaskStatus(taskId: string, newStatus: TaskStatus): Promise<CareTask> {
    tasksDatabase = tasksDatabase.map((task) =>
      task.id === taskId ? { ...task, status: newStatus } : task
    );
    const updated = tasksDatabase.find((t) => t.id === taskId);
    return Promise.resolve(updated!);
  },
};
