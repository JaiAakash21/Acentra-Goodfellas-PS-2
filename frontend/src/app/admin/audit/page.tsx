"use client";

import { AppShell } from "@/components/AppShell";
import { AuditTable } from "@/components/AuditTable";

export default function AdminAuditPage() {
  return (
    <AppShell allow={["ADMIN"]}>
      <AuditTable title="Audit & security events" />
    </AppShell>
  );
}
