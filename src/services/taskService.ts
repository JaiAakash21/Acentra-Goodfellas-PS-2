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

  async addTask(task: CareTask): Promise<CareTask> {
    const existingIndex = tasksDatabase.findIndex((t) => t.id === task.id);
    if (existingIndex >= 0) {
      tasksDatabase[existingIndex] = task;
    } else {
      tasksDatabase = [task, ...tasksDatabase];
    }
    return Promise.resolve(task);
  },
};
