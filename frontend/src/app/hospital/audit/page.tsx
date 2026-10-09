"use client";

import { AppShell } from "@/components/AppShell";
import { AuditTable } from "@/components/AuditTable";

export default function HospitalAuditPage() {
  return (
    <AppShell allow={["HOSPITAL_AUTHORITY", "ADMIN"]}>
      <AuditTable title="Audit trail" />
    </AppShell>
  );
}
