'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { Patient } from '@/types/patient';
import { CareTask } from '@/types/task';
import { patientService } from '@/services/patientService';
import { taskService } from '@/services/taskService';

interface PatientContextType {
  patient: Patient | null;
  tasks: CareTask[];
  isLoading: boolean;
  error: string | null;
  refreshTasks: () => Promise<void>;
  updateTaskStatus: (taskId: string, newStatus: string) => Promise<void>;
}

const PatientContext = createContext<PatientContextType>({
  patient: null,
  tasks: [],
  isLoading: true,
  error: null,
  refreshTasks: async () => {},
  updateTaskStatus: async () => {},
});

export const PatientProvider = ({ children }: { children: React.ReactNode }) => {
  const [patient, setPatient] = useState<Patient | null>(null);
  const [tasks, setTasks] = useState<CareTask[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [patientData, taskList] = await Promise.all([
        patientService.getPatientProfile('SYN-PAT-001'),
        taskService.getTasks('SYN-PAT-001'),
      ]);
      setPatient(patientData);
      setTasks(taskList);
    } catch (err: any) {
      setError(err?.message || 'Failed to load patient data.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const refreshTasks = useCallback(async () => {
    try {
      const taskList = await taskService.getTasks('SYN-PAT-001');
      setTasks(taskList);
    } catch {
      // silent
    }
  }, []);

  const updateTaskStatus = useCallback(async (taskId: string, newStatus: string) => {
    await taskService.updateTaskStatus(taskId, newStatus as any);
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, status: newStatus as any } : t))
    );
  }, []);

  return (
    <PatientContext.Provider value={{ patient, tasks, isLoading, error, refreshTasks, updateTaskStatus }}>
      {children}
    </PatientContext.Provider>
  );
};

export const usePatient = () => useContext(PatientContext);
