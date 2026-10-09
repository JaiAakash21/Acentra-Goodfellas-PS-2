"use client";

/**
 * Patient register.
 *
 * Adding a patient here creates a synthetic record. The identifier is always
 * prefixed `SYN-`, and the form says so, because a record in this system must
 * never be mistaken for a real one.
 */

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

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
import type { PatientProfile } from "@/types/api";

export default function HospitalPatientsPage() {
  return (
    <AppShell allow={["HOSPITAL_AUTHORITY", "ADMIN"]}>
      <PatientRegister />
    </AppShell>
  );
}

function PatientRegister() {
  const [patients, setPatients] = useState<PatientProfile[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [created, setCreated] = useState<{
    patient: PatientProfile;
    loginEmail: string | null;
  } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setPatients(await api.listPatients(search || undefined));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load patients.",
      );
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-6">
      <section className="relative isolate overflow-hidden rounded-2xl bg-gradient-to-br from-teal-950 via-teal-800 to-cyan-800 px-6 py-7 text-white shadow-lg shadow-teal-950/10 sm:px-8 sm:py-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full border border-white/10"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-4 -top-12 h-48 w-48 rounded-full border border-white/10"
        />
        <div className="relative flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs font-medium text-teal-50 backdrop-blur">
              <span className="h-1.5 w-1.5 rounded-full bg-teal-300" />
              HOSPITAL WORKSPACE
            </span>
            <h1 className="mt-4 text-3xl font-semibold tracking-tight sm:text-4xl">
              Patient register
            </h1>
            <p className="mt-2 max-w-xl text-sm leading-6 text-teal-50/85 sm:text-base">
              Keep synthetic patient profiles organised and ready for their
              follow-up journey.
            </p>
          </div>
          <Button
            onClick={() => setShowCreate(true)}
            className="w-full bg-white text-teal-900 shadow-sm hover:bg-teal-50 sm:w-auto"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 20 20"
              fill="none"
              className="h-4 w-4"
            >
              <path
                d="M10 4.25v11.5M4.25 10h11.5"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
              />
            </svg>
            Add a patient
          </Button>
        </div>
        <div className="relative mt-7 flex items-center gap-2 border-t border-white/15 pt-4 text-xs text-teal-50/80">
          <svg
            aria-hidden="true"
            viewBox="0 0 20 20"
            fill="none"
            className="h-4 w-4 shrink-0"
          >
            <path
              d="M10 2.5 3.75 5v4.4c0 3.72 2.66 6.91 6.25 8.1 3.59-1.19 6.25-4.38 6.25-8.1V5L10 2.5Z"
              stroke="currentColor"
              strokeWidth="1.4"
              strokeLinejoin="round"
            />
            <path
              d="m7.3 9.8 1.8 1.8 3.7-3.8"
              stroke="currentColor"
              strokeWidth="1.4"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          Synthetic records only · Do not enter real patient information
        </div>
      </section>

      <Card className="overflow-hidden">
        <div className="flex flex-col gap-4 border-b border-ink-200 px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="text-lg font-semibold tracking-tight text-ink-900">
                Your directory
              </h2>
              {!loading && !error ? (
                <Badge tone="teal">{patients.length}</Badge>
              ) : null}
            </div>
            <p className="mt-1 text-sm text-ink-500">
              Patients within your hospital scope
            </p>
          </div>
          <div className="w-full sm:max-w-sm">
            <Field label="Search patients" htmlFor="patient-search">
              <div className="relative">
                <svg
                  aria-hidden="true"
                  viewBox="0 0 20 20"
                  fill="none"
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400"
                >
                  <circle
                    cx="8.75"
                    cy="8.75"
                    r="5.75"
                    stroke="currentColor"
                    strokeWidth="1.5"
                  />
                  <path
                    d="m13 13 4 4"
                    stroke="currentColor"
                    strokeWidth="1.5"
                    strokeLinecap="round"
                  />
                </svg>
                <input
                  id="patient-search"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Name or synthetic ID"
                  className={`${inputClass} pl-9`}
                />
              </div>
            </Field>
          </div>
        </div>

        <div className="px-5 py-5 sm:px-6">
          {loading ? <Spinner label="Loading patients…" /> : null}
          {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}

          {!loading && !error && patients.length === 0 ? (
            <EmptyState
              title={search ? "No matching patients" : "Your directory is ready"}
              description={
                search
                  ? "Try another name or synthetic identifier."
                  : "Add your first synthetic patient profile to get started. You can create a case and build a follow-up plan next."
              }
              action={
                !search ? (
                  <Button
                    onClick={() => setShowCreate(true)}
                    className="mt-2"
                  >
                    <svg
                      aria-hidden="true"
                      viewBox="0 0 20 20"
                      fill="none"
                      className="h-4 w-4"
                    >
                      <path
                        d="M10 4.25v11.5M4.25 10h11.5"
                        stroke="currentColor"
                        strokeWidth="1.8"
                        strokeLinecap="round"
                      />
                    </svg>
                    Add first patient
                  </Button>
                ) : null
              }
            />
          ) : null}

          {patients.length > 0 && !loading ? (
            <>
              <div className="mb-3 flex items-center justify-between text-xs text-ink-500">
                <span>
                  Showing {patients.length}{" "}
                  {patients.length === 1 ? "profile" : "profiles"}
                </span>
                <span className="hidden sm:inline">Select a profile to view its cases</span>
              </div>

              <div className="hidden overflow-hidden rounded-xl border border-ink-200 md:block">
                <table className="w-full text-left text-sm">
                  <thead className="bg-ink-50/80">
                    <tr className="border-b border-ink-200 text-[11px] uppercase tracking-wider text-ink-500">
                      <th scope="col" className="px-4 py-3 font-semibold">Patient</th>
                      <th scope="col" className="px-4 py-3 font-semibold">Synthetic ID</th>
                      <th scope="col" className="px-4 py-3 font-semibold">Date of birth</th>
                      <th scope="col" className="px-4 py-3 font-semibold">Language</th>
                      <th scope="col" className="px-4 py-3 font-semibold">City</th>
                      <th scope="col" className="px-4 py-3 text-right font-semibold">
                        <span className="sr-only">Actions</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-ink-100">
                    {patients.map((patient) => (
                      <tr
                        key={patient.id}
                        className="group transition-colors hover:bg-teal-50/40"
                      >
                        <td className="px-4 py-3.5">
                          <div className="flex items-center gap-3">
                            <PatientAvatar name={patient.full_name} />
                            <span className="font-medium text-ink-900">
                              {patient.full_name}
                            </span>
                          </div>
                        </td>
                        <td className="px-4 py-3.5">
                          <span className="rounded-md bg-ink-100 px-2 py-1 font-mono text-xs text-ink-700">
                            {patient.synthetic_mrn}
                          </span>
                        </td>
                        <td className="px-4 py-3.5 text-ink-600">
                          {formatDate(patient.date_of_birth)}
                        </td>
                        <td className="px-4 py-3.5">
                          <Badge tone="neutral">
                            {languageLabel(patient.preferred_language)}
                          </Badge>
                        </td>
                        <td className="px-4 py-3.5 text-ink-600">
                          {patient.city ?? "—"}
                        </td>
                        <td className="px-4 py-3.5 text-right">
                          <PatientCasesLink patient={patient} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <ul className="space-y-3 md:hidden">
                {patients.map((patient) => (
                  <li
                    key={patient.id}
                    className="rounded-xl border border-ink-200 bg-white p-4 shadow-sm"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex min-w-0 items-center gap-3">
                        <PatientAvatar name={patient.full_name} />
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-ink-900">
                            {patient.full_name}
                          </p>
                          <p className="mt-1 font-mono text-xs text-ink-500">
                            {patient.synthetic_mrn}
                          </p>
                        </div>
                      </div>
                      <Badge tone="violet">Synthetic</Badge>
                    </div>
                    <div className="mt-4 grid grid-cols-2 gap-3 border-t border-ink-100 pt-3">
                      <PatientDetail label="Date of birth">
                        {formatDate(patient.date_of_birth)}
                      </PatientDetail>
                      <PatientDetail label="Language">
                        {languageLabel(patient.preferred_language)}
                      </PatientDetail>
                      <PatientDetail label="City">
                        {patient.city ?? "—"}
                      </PatientDetail>
                      <div className="flex items-end justify-end">
                        <PatientCasesLink patient={patient} />
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </>
          ) : null}
        </div>
      </Card>

      <CreatePatientModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        onCreated={(patient, loginEmail) => {
          setShowCreate(false);
          setCreated({ patient, loginEmail });
          void load();
        }}
      />

      <Modal
        open={created !== null}
        onClose={() => setCreated(null)}
        title="Patient created"
      >
        {created ? (
          <div className="space-y-5">
            <div className="rounded-xl border border-emerald-200 bg-gradient-to-br from-emerald-50 to-teal-50 p-4">
              <div className="flex items-start gap-3">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
                  <svg aria-hidden="true" viewBox="0 0 20 20" fill="none" className="h-5 w-5">
                    <path
                      d="m4.5 10.25 3.6 3.6 7.4-7.7"
                      stroke="currentColor"
                      strokeWidth="1.8"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-emerald-950">
                    {created.patient.full_name} is in your directory
                  </p>
                  <p className="mt-1 text-xs text-emerald-800">
                    Synthetic patient profile created successfully
                  </p>
                  <span className="mt-3 inline-flex rounded-md border border-emerald-200 bg-white/80 px-2.5 py-1 font-mono text-xs font-medium text-emerald-900">
                    {created.patient.synthetic_mrn}
                  </span>
                </div>
              </div>
            </div>

            {created.loginEmail ? (
              <div className="rounded-lg border border-teal-200 bg-teal-50 px-4 py-3">
                <p className="text-xs font-semibold uppercase tracking-wide text-teal-800">
                  Patient portal login
                </p>
                <p className="mt-1 text-sm text-teal-950">
                  Created for <span className="font-mono">{created.loginEmail}</span>
                </p>
                <p className="mt-1 text-xs leading-5 text-teal-800">
                  Share the password you chose with the patient. It cannot be
                  viewed again.
                </p>
              </div>
            ) : (
              <div className="rounded-lg border border-ink-200 bg-ink-50 px-4 py-3">
                <p className="text-sm font-medium text-ink-800">
                  No patient login was created
                </p>
                <p className="mt-1 text-xs leading-5 text-ink-600">
                  You can still prepare the patient&apos;s plan. A login is
                  needed before they can view it in the portal.
                </p>
              </div>
            )}

            <div className="rounded-xl border border-ink-200 p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-ink-500">
                What to do next
              </p>
              <ol className="mt-3 space-y-3">
                {[
                  "Create a case for this patient",
                  "Upload their discharge summary",
                  "Run the pipeline and review flagged items",
                ].map((step, index) => (
                  <li key={step} className="flex items-center gap-3 text-sm text-ink-700">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-teal-50 text-xs font-semibold text-teal-800 ring-1 ring-inset ring-teal-200">
                      {index + 1}
                    </span>
                    {step}
                  </li>
                ))}
              </ol>
            </div>

            <div className="flex justify-end gap-2">
              <Button variant="secondary" onClick={() => setCreated(null)}>
                Close
              </Button>
              <Link
                href="/hospital/cases"
                className="inline-flex items-center justify-center rounded-lg bg-teal-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-teal-800"
              >
                Go to cases
              </Link>
            </div>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}

function PatientAvatar({ name }: { name: string }) {
  const initials = name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] ?? "")
    .join("")
    .toUpperCase();

  return (
    <span
      aria-hidden="true"
      className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-teal-100 to-cyan-100 text-sm font-semibold text-teal-800 ring-1 ring-inset ring-teal-200/70"
    >
      {initials || "?"}
    </span>
  );
}

function PatientDetail({
  label,
  children,
}: {
  label: string;
  children: string;
}) {
  return (
    <div className="min-w-0">
      <p className="text-[10px] font-semibold uppercase tracking-wider text-ink-400">
        {label}
      </p>
      <p className="mt-1 truncate text-xs font-medium text-ink-700">{children}</p>
    </div>
  );
}

function PatientCasesLink({ patient }: { patient: PatientProfile }) {
  return (
    <Link
      href={`/hospital/cases?search=${encodeURIComponent(patient.synthetic_mrn)}`}
      className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-teal-800 transition hover:bg-teal-50 hover:text-teal-950 focus-visible:outline focus-visible:outline-2 focus-visible:outline-teal-600"
    >
      View cases
      <svg
        aria-hidden="true"
        viewBox="0 0 20 20"
        fill="none"
        className="h-3.5 w-3.5"
      >
        <path
          d="M4.5 10h11m-4.5-4.5L15.5 10 11 14.5"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </Link>
  );
}

function languageLabel(language: string) {
  const labels: Record<string, string> = {
    en: "English",
    hi: "Hindi",
    ta: "Tamil",
  };
  return labels[language] ?? language;
}

function CreatePatientModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: (patient: PatientProfile, loginEmail: string | null) => void;
}) {
  const { user } = useAuth();
  const [fullName, setFullName] = useState("");
  const [hospitalId, setHospitalId] = useState("");
  const [mrn, setMrn] = useState("");
  const [dob, setDob] = useState("");
  const [sex, setSex] = useState("");
  const [phone, setPhone] = useState("");
  const [language, setLanguage] = useState("en");
  const [city, setCity] = useState("");
  const [withLogin, setWithLogin] = useState(true);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [issues, setIssues] = useState<string[]>([]);

  useEffect(() => {
    if (open && user?.hospitals.length === 1) {
      setHospitalId(String(user.hospitals[0]!.id));
    }
  }, [open, user]);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    setIssues([]);
    try {
      const result = await api.createPatient({
        hospital_id: Number(hospitalId),
        full_name: fullName.trim(),
        synthetic_mrn: mrn.trim() || undefined,
        date_of_birth: dob || undefined,
        sex: sex || undefined,
        phone: phone.trim() || undefined,
        preferred_language: language,
        city: city.trim() || undefined,
        login_email: withLogin ? loginEmail.trim() : undefined,
        login_password: withLogin ? loginPassword : undefined,
      });
      setFullName("");
      setMrn("");
      setDob("");
      setPhone("");
      setCity("");
      setLoginEmail("");
      setLoginPassword("");
      onCreated(result.patient, result.login_email);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
        const detail = err.details as { issues?: string[] };
        if (Array.isArray(detail?.issues)) setIssues(detail.issues);
      } else {
        setError("Could not create the patient.");
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="New synthetic patient" wide>
      <form onSubmit={submit} className="space-y-4">
        <div className="flex items-start gap-3 rounded-xl border border-violet-200 bg-violet-50 px-4 py-3">
          <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-white text-violet-700 ring-1 ring-inset ring-violet-200">
            <svg aria-hidden="true" viewBox="0 0 20 20" fill="none" className="h-4 w-4">
              <path
                d="M10 2.5 3.75 5v4.4c0 3.72 2.66 6.91 6.25 8.1 3.59-1.19 6.25-4.38 6.25-8.1V5L10 2.5Z"
                stroke="currentColor"
                strokeWidth="1.4"
                strokeLinejoin="round"
              />
              <path
                d="m7.3 9.8 1.8 1.8 3.7-3.8"
                stroke="currentColor"
                strokeWidth="1.4"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </span>
          <p className="text-xs leading-5 text-violet-900">
            <strong className="font-semibold">Synthetic data only.</strong>{" "}
            Do not enter a real person&apos;s name, identifier or contact
            details.
          </p>
        </div>

        <section className="space-y-4 rounded-xl border border-ink-200 p-4">
          <div>
            <h3 className="text-sm font-semibold text-ink-900">Profile details</h3>
            <p className="mt-0.5 text-xs text-ink-500">
              Add the basic details used to organise this synthetic record.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Full name" htmlFor="p-name">
              <input
                id="p-name"
                required
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                className={inputClass}
                placeholder="Anandhi Raman (synthetic)"
              />
            </Field>

            <Field label="Hospital" htmlFor="p-hospital">
              <select
                id="p-hospital"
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
          </div>

          <Field
            label="Synthetic identifier"
            htmlFor="p-mrn"
            hint="Leave blank to generate one. If you set it, it must start with SYN-."
          >
            <input
              id="p-mrn"
              value={mrn}
              onChange={(event) => setMrn(event.target.value)}
              className={inputClass}
              placeholder="SYN-MGH-0004 (optional)"
            />
          </Field>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Field label="Date of birth" htmlFor="p-dob">
              <input
                id="p-dob"
                type="date"
                value={dob}
                onChange={(event) => setDob(event.target.value)}
                className={inputClass}
              />
            </Field>

            <Field label="Sex" htmlFor="p-sex">
              <select
                id="p-sex"
                value={sex}
                onChange={(event) => setSex(event.target.value)}
                className={inputClass}
              >
                <option value="">Not stated</option>
                <option value="Female">Female</option>
                <option value="Male">Male</option>
                <option value="Other">Other</option>
              </select>
            </Field>

            <Field label="Language" htmlFor="p-lang">
              <select
                id="p-lang"
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                className={inputClass}
              >
                <option value="en">English</option>
                <option value="ta">Tamil</option>
                <option value="hi">Hindi</option>
              </select>
            </Field>

            <Field label="City" htmlFor="p-city">
              <input
                id="p-city"
                value={city}
                onChange={(event) => setCity(event.target.value)}
                className={inputClass}
                placeholder="Chennai"
              />
            </Field>
          </div>

          <Field label="Phone" htmlFor="p-phone">
            <input
              id="p-phone"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              className={inputClass}
              placeholder="+91-00-0000-0000"
            />
          </Field>
        </section>

        <div className="rounded-xl border border-teal-200 bg-gradient-to-br from-teal-50/80 to-white px-4 py-4">
          <label className="flex cursor-pointer items-start gap-3 text-sm font-medium text-ink-900">
            <input
              type="checkbox"
              checked={withLogin}
              onChange={(event) => setWithLogin(event.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-ink-300 text-teal-700 focus:ring-teal-500"
            />
            <span>
              <span className="block">Create a patient portal login</span>
              <span className="mt-1 block text-xs font-normal leading-5 text-ink-600">
                The patient can sign in to view their plan after it is ready.
                You can also add an account later.
              </span>
            </span>
          </label>

          {withLogin ? (
            <div className="mt-4 grid gap-3 border-t border-teal-100 pt-4 sm:grid-cols-2">
              <Field label="Email" htmlFor="p-email">
                <input
                  id="p-email"
                  type="email"
                  required={withLogin}
                  value={loginEmail}
                  onChange={(event) => setLoginEmail(event.target.value)}
                  className={inputClass}
                  placeholder="patient.name@carebridge.local"
                />
              </Field>

              <Field
                label="Password"
                htmlFor="p-password"
                hint="At least 10 characters, with a letter and a digit. Avoid common words."
              >
                <input
                  id="p-password"
                  type="password"
                  required={withLogin}
                  minLength={10}
                  value={loginPassword}
                  onChange={(event) => setLoginPassword(event.target.value)}
                  className={inputClass}
                />
              </Field>
            </div>
          ) : null}
        </div>

        {error ? <ErrorNotice message={error} /> : null}
        {issues.length > 0 ? (
          <ul className="space-y-0.5">
            {issues.map((issue) => (
              <li key={issue} className="text-xs text-red-700">
                • {issue}
              </li>
            ))}
          </ul>
        ) : null}

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving || !fullName || !hospitalId}>
            {saving ? "Creating…" : "Create patient"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
