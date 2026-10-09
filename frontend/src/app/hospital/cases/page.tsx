"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Field,
  Modal,
  Spinner,
  inputClass,
} from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { ApiError, api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { CaseSummary, PatientProfile } from "@/types/api";

const STATUSES = [
  "",
  "CREATED",
  "DOCUMENT_UPLOADED",
  "PROCESSING",
  "NEEDS_REVIEW",
  "PLAN_ACTIVE",
  "FAILED",
];

const STATUS_TONE: Record<string, "neutral" | "teal" | "amber" | "red" | "green"> = {
  CREATED: "neutral",
  DOCUMENT_UPLOADED: "neutral",
  PROCESSING: "teal",
  NEEDS_REVIEW: "amber",
  PLAN_ACTIVE: "green",
  FAILED: "red",
};

export default function CasesPage() {
  return (
    <AppShell allow={["HOSPITAL_AUTHORITY", "ADMIN"]}>
      <Suspense fallback={<Spinner label="Loading cases…" />}>
        <CasesList />
      </Suspense>
    </AppShell>
  );
}

function CasesList() {
  const { user } = useAuth();
  // Arriving from the patient register pre-fills the search with their id.
  const searchParams = useSearchParams();
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState(() => searchParams.get("search") ?? "");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const page = await api.listCases({
        search: search || undefined,
        status: status || undefined,
        limit: 50,
      });
      setCases(page.items);
      setTotal(page.total);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load cases.",
      );
    } finally {
      setLoading(false);
    }
  }, [search, status]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader
          title="Cases"
          subtitle={`${total} case${total === 1 ? "" : "s"} in your scope`}
          action={
            user?.role === "HOSPITAL_AUTHORITY" ? (
              <Button onClick={() => setShowCreate(true)}>New synthetic case</Button>
            ) : null
          }
        />

        <div className="flex flex-wrap items-end gap-3 border-b border-ink-200 px-5 py-3">
          <div className="min-w-[14rem] flex-1">
            <Field label="Search" htmlFor="case-search">
              <input
                id="case-search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Case reference, patient name or MRN"
                className={inputClass}
              />
            </Field>
          </div>
          <div className="w-48">
            <Field label="Status" htmlFor="case-status">
              <select
                id="case-status"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
                className={inputClass}
              >
                {STATUSES.map((value) => (
                  <option key={value || "all"} value={value}>
                    {value ? value.replace(/_/g, " ").toLowerCase() : "All statuses"}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </div>

        <div className="px-5 py-4">
          {loading ? <Spinner label="Loading cases…" /> : null}
          {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}

          {!loading && !error && cases.length === 0 ? (
            <EmptyState
              title="No cases match"
              description="Adjust the filters, or create a synthetic case to demonstrate the flow."
            />
          ) : null}

          {cases.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-ink-200 text-xs uppercase tracking-wide text-ink-500">
                    <th scope="col" className="py-2 pr-4 font-medium">Reference</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Patient</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Department</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Discharged</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Status</th>
                    <th scope="col" className="py-2 font-medium">
                      <span className="sr-only">Open</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {cases.map((entry) => (
                    <tr key={entry.id} className="hover:bg-ink-50">
                      <td className="py-2.5 pr-4 font-mono text-xs text-ink-800">
                        {entry.case_reference}
                      </td>
                      <td className="py-2.5 pr-4">
                        <span className="text-ink-900">
                          {entry.patient?.full_name ?? "—"}
                        </span>
                        {entry.patient?.synthetic_mrn ? (
                          <span className="ml-1.5 font-mono text-xs text-ink-500">
                            {entry.patient.synthetic_mrn}
                          </span>
                        ) : null}
                      </td>
                      <td className="py-2.5 pr-4 text-ink-600">
                        {entry.department ?? "—"}
                      </td>
                      <td className="py-2.5 pr-4 text-ink-600">
                        {formatDate(entry.discharge_date)}
                      </td>
                      <td className="py-2.5 pr-4">
                        <Badge tone={STATUS_TONE[entry.status] ?? "neutral"}>
                          {entry.status.replace(/_/g, " ").toLowerCase()}
                        </Badge>
                      </td>
                      <td className="py-2.5 text-right">
                        <Link
                          href={`/hospital/cases/${entry.id}`}
                          className="text-sm font-medium text-teal-800 hover:underline"
                        >
                          Open
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
        </div>
      </Card>

      <CreateCaseModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        onCreated={() => {
          setShowCreate(false);
          void load();
        }}
      />
    </div>
  );
}

function CreateCaseModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}) {
  const { user } = useAuth();
  const [patients, setPatients] = useState<PatientProfile[]>([]);
  const [patientId, setPatientId] = useState("");
  const [hospitalId, setHospitalId] = useState("");
  const [diagnosis, setDiagnosis] = useState("");
  const [department, setDepartment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    api
      .listPatients()
      .then(setPatients)
      .catch(() => setPatients([]));
    if (user?.hospitals.length === 1) {
      setHospitalId(String(user.hospitals[0]!.id));
    }
  }, [open, user]);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await api.createCase({
        patient_id: Number(patientId),
        hospital_id: Number(hospitalId),
        primary_diagnosis_text: diagnosis || undefined,
        department: department || undefined,
      });
      setPatientId("");
      setDiagnosis("");
      setDepartment("");
      onCreated();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not create the case.",
      );
    } finally {
      setSaving(false);
    }
  };

  const selectedPatient = patients.find((p) => String(p.id) === patientId);

  return (
    <Modal open={open} onClose={onClose} title="Create a synthetic case">
      <form onSubmit={submit} className="space-y-4">
        <p className="rounded-lg border border-violet-200 bg-violet-50 px-3 py-2 text-xs text-violet-900">
          Cases created here are marked synthetic. Do not enter real patient
          information.
        </p>

        <Field label="Patient" htmlFor="patient">
          <select
            id="patient"
            required
            value={patientId}
            onChange={(event) => {
              setPatientId(event.target.value);
              const chosen = patients.find(
                (p) => String(p.id) === event.target.value,
              );
              if (chosen) setHospitalId(String(chosen.hospital_id));
            }}
            className={inputClass}
          >
            <option value="">Choose a patient…</option>
            {patients.map((patient) => (
              <option key={patient.id} value={patient.id}>
                {patient.full_name} · {patient.synthetic_mrn}
              </option>
            ))}
          </select>
        </Field>

        <Field
          label="Hospital"
          htmlFor="hospital"
          hint={
            selectedPatient
              ? "Set from the selected patient's hospital."
              : undefined
          }
        >
          <select
            id="hospital"
            required
            value={hospitalId}
            onChange={(event) => setHospitalId(event.target.value)}
            className={inputClass}
          >
            <option value="">Choose a hospital…</option>
            {(user?.hospitals ?? []).map((hospital) => (
              <option key={hospital.id} value={hospital.id}>
                {hospital.name}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Department" htmlFor="department">
          <input
            id="department"
            value={department}
            onChange={(event) => setDepartment(event.target.value)}
            placeholder="e.g. Cardiology"
            className={inputClass}
          />
        </Field>

        <Field
          label="Primary diagnosis (optional)"
          htmlFor="diagnosis"
          hint="If left blank, it is taken from the uploaded summary when stated."
        >
          <input
            id="diagnosis"
            value={diagnosis}
            onChange={(event) => setDiagnosis(event.target.value)}
            className={inputClass}
          />
        </Field>

        {error ? <ErrorNotice message={error} /> : null}

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving || !patientId || !hospitalId}>
            {saving ? "Creating…" : "Create case"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
