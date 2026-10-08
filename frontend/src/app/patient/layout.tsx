'use client';

import React, { useState } from 'react';
import { PatientProvider, usePatient } from '@/contexts/PatientContext';
import { Sidebar } from '@/components/patient/Sidebar';
import { TopBar } from '@/components/patient/TopBar';
import { AssistantModal } from '@/components/patient/AssistantModal';
import { EvidenceDrawer } from '@/components/patient/EvidenceDrawer';
import { ProviderModal } from '@/components/patient/ProviderModal';
import { mockPatient } from '@/data/mockPatient';

function PatientLayoutInner({ children }: { children: React.ReactNode }) {
  const { patient } = usePatient();
  const [isAssistantOpen, setIsAssistantOpen] = useState(false);

  // Use patient from context, fallback to mock while loading
  const displayPatient = patient || mockPatient;

  return (
    <div className="flex min-h-screen bg-slate-100 font-sans">
      <Sidebar onOpenAssistant={() => setIsAssistantOpen(true)} />
      <div className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
        <TopBar patient={displayPatient} />
        <main className="flex-1">
          {children}
        </main>
      </div>
      <AssistantModal
        isOpen={isAssistantOpen}
        onClose={() => setIsAssistantOpen(false)}
      />
    </div>
  );
}

export default function PatientLayout({ children }: { children: React.ReactNode }) {
  return (
    <PatientProvider>
      <PatientLayoutInner>{children}</PatientLayoutInner>
    </PatientProvider>
  );
}
