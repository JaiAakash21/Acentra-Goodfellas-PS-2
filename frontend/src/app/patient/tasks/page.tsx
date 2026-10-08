'use client';

import React, { useMemo, useState } from 'react';
import { CheckSquare, Filter } from 'lucide-react';
import { usePatient } from '@/contexts/PatientContext';
import { TaskCard } from '@/components/patient/TaskCard';
import { EvidenceDrawer } from '@/components/patient/EvidenceDrawer';
<<<<<<< HEAD
import { ProviderModal } from '@/components/patient/ProviderModal';
import { useLanguage } from '@/locales/LanguageContext';
import { providerService } from '@/services/providerService';
import { Provider } from '@/types/provider';
import { CareTask } from '@/types/task';
=======
import { useLanguage } from '@/locales/LanguageContext';
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

const filterOptions = ['ALL', 'PENDING', 'IN_PROGRESS', 'COMPLETED', 'NEEDS_REVIEW'] as const;
type FilterType = (typeof filterOptions)[number];

export default function TasksPage() {
  const { tasks, isLoading, error, updateTaskStatus } = usePatient();
  const { t } = useLanguage();
  const [activeFilter, setActiveFilter] = useState<FilterType>('ALL');
  const [evidenceTaskId, setEvidenceTaskId] = useState<string | null>(null);
<<<<<<< HEAD
  
  // Provider Modal State
  const [providerId, setProviderId] = useState<string | null>(null);
  const [selectedProviders, setSelectedProviders] = useState<Provider[]>([]);
=======
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65

  const filteredTasks = useMemo(() => {
    if (activeFilter === 'ALL') return tasks;
    return tasks.filter((task) => task.status === activeFilter);
  }, [activeFilter, tasks]);

  const selectedEvidenceTask = tasks.find((task) => task.id === evidenceTaskId) || null;

  const handleToggleTaskStatus = async (taskId: string) => {
    const targetTask = tasks.find((task) => task.id === taskId);
    if (!targetTask) return;
    const nextStatus = targetTask.status === 'COMPLETED' ? 'PENDING' : 'COMPLETED';
    await updateTaskStatus(taskId, nextStatus);
  };

<<<<<<< HEAD
  const handleOpenProviderModal = async (task: CareTask) => {
    const allProviders = await providerService.getProviders();
    
    let filtered = allProviders;
    if (task.type === 'TEST') {
      filtered = allProviders.filter(p => 
        (p.specialty || '').toLowerCase().includes('diagnostic') || 
        (p.specialty || '').toLowerCase().includes('pathology') || 
        (p.specialty || '').toLowerCase().includes('hematology') ||
        (p.facility || '').toLowerCase().includes('diagnostic') ||
        (p.name || '').toLowerCase().includes('lab')
      );
    } else if (task.type === 'APPOINTMENT' || task.type === 'FOLLOW_UP') {
      filtered = allProviders.filter(p => 
        (p.specialty || '').toLowerCase().includes('cardiology') ||
        (p.specialty || '').toLowerCase().includes('physician')
      );
    }
    
    filtered.sort((a, b) => b.compatibility - a.compatibility);

    setSelectedProviders(filtered);
    setProviderId('open');
  };

=======
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
  if (isLoading) {
    return <div className="min-h-[60vh] flex items-center justify-center text-slate-500">Loading tasks...</div>;
  }

  if (error) {
    return <div className="min-h-[60vh] flex items-center justify-center text-red-600">{error}</div>;
  }

  return (
    <div className="p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto space-y-6">
      <div className="bg-white border border-slate-200 rounded-3xl p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <CheckSquare className="w-6 h-6 text-cyan-600" />
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 tracking-tight">{t.tasksTitle}</h1>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm">
        <div className="flex items-center gap-2 mb-4 text-slate-700">
          <Filter className="w-4 h-4" />
          <span className="text-sm font-bold uppercase tracking-wide">Filters</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {filterOptions.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setActiveFilter(option)}
              className={`px-3 py-2 rounded-xl text-xs font-bold transition-all ${
                activeFilter === option
                  ? 'bg-cyan-600 text-white shadow-sm'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {option === 'ALL' ? t.allTasks : option === 'IN_PROGRESS' ? t.inProgress : option === 'NEEDS_REVIEW' ? t.underReview : option}
            </button>
          ))}
        </div>
      </div>

      {filteredTasks.length === 0 ? (
        <div className="bg-white border border-dashed border-slate-200 rounded-2xl p-12 text-center text-slate-500">
          {t.noTasksForThisFilter}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filteredTasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              onOpenEvidence={(id) => setEvidenceTaskId(id)}
<<<<<<< HEAD
              onOpenProvider={handleOpenProviderModal}
=======
              onOpenProvider={() => undefined}
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
              onToggleStatus={handleToggleTaskStatus}
            />
          ))}
        </div>
      )}

      <EvidenceDrawer
        isOpen={!!evidenceTaskId}
        onClose={() => setEvidenceTaskId(null)}
        evidence={selectedEvidenceTask?.sourceEvidence || null}
        task={selectedEvidenceTask}
      />
<<<<<<< HEAD
      
      <ProviderModal
        isOpen={!!providerId}
        onClose={() => setProviderId(null)}
        providers={selectedProviders}
        title={selectedProviders.length > 0 && (selectedProviders[0].specialty || '').toLowerCase().includes('cardio') ? 'Nearby Specialists & Clinics' : 'Nearby Diagnostic Centers'}
      />
=======
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
    </div>
  );
}
