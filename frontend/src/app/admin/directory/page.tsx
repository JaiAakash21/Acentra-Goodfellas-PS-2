"use client";

/**
 * Synthetic provider directory.
 *
 * This is the only source provider matching ever reads from, so everything
 * created here is explicitly marked synthetic and every change is audited.
 */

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
import { ApiError, api } from "@/lib/api";
import type { ProviderRecord } from "@/types/api";

const SERVICE_PRESETS = [
  { code: "CBC", name: "Complete Blood Count (CBC)", category: "LAB" },
  { code: "LIPID", name: "Lipid profile", category: "LAB" },
  { code: "FBS", name: "Fasting blood glucose", category: "LAB" },
  { code: "HBA1C", name: "HbA1c", category: "LAB" },
  { code: "ECG", name: "Electrocardiogram (ECG)", category: "LAB" },
  { code: "ECHO", name: "Echocardiogram", category: "LAB" },
  { code: "XRAY", name: "X-ray imaging", category: "LAB" },
  { code: "CARDIOLOGY", name: "Cardiology consultation", category: "CONSULT" },
  { code: "ORTHOPAEDICS", name: "Orthopaedic consultation", category: "CONSULT" },
  { code: "GENERAL_MEDICINE", name: "General medicine consultation", category: "CONSULT" },
  { code: "PHYSIOTHERAPY", name: "Physiotherapy and rehabilitation", category: "THERAPY" },
  { code: "WOUND_CARE", name: "Dressing and wound care", category: "THERAPY" },
];

export default function AdminDirectoryPage() {
  return (
    <AppShell allow={["ADMIN"]}>
      <AdminDirectory />
    </AppShell>
  );
}

function AdminDirectory() {
  const [providers, setProviders] = useState<ProviderRecord[]>([]);
  const [facilities, setFacilities] = useState<
    Array<{ id: number; name: string; code: string; city: string }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [serviceTarget, setServiceTarget] = useState<ProviderRecord | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [providerList, facilityList] = await Promise.all([
        api.listProviders({}),
        api.facilities(),
      ]);
      setProviders(providerList);
      setFacilities(facilityList);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load the directory.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader
          title="Provider directory"
          subtitle="Every row is synthetic. Provider matching reads only from here — it never invents a provider or an availability."
          action={<Button onClick={() => setShowCreate(true)}>New provider</Button>}
        />

        <div className="px-5 py-4">
          {loading ? <Spinner label="Loading directory…" /> : null}
          {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}
          {actionError ? <ErrorNotice message={actionError} /> : null}

          {!loading && providers.length === 0 ? (
            <EmptyState title="No providers yet." />
          ) : null}

          {providers.length > 0 ? (
            <ul className="space-y-3">
              {providers.map((provider) => (
                <li
                  key={provider.id}
                  className="rounded-lg border border-ink-200 px-4 py-3"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-ink-900">
                        {provider.display_name}
                      </p>
                      <p className="mt-0.5 text-xs text-ink-600">
                        {[
                          provider.specialty,
                          provider.facility_name,
                          provider.facility_city,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                      <p className="mt-0.5 font-mono text-xs text-ink-500">
                        {provider.code}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge tone="violet">Synthetic</Badge>
                      <Badge tone={provider.is_active ? "green" : "red"}>
                        {provider.is_active ? "active" : "inactive"}
                      </Badge>
                      <Button
                        variant="secondary"
                        onClick={() => setServiceTarget(provider)}
                      >
                        Add service
                      </Button>
                    </div>
                  </div>

                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {provider.services.length === 0 ? (
                      <span className="text-xs text-ink-500">
                        No services recorded — this provider will never be matched.
                      </span>
                    ) : (
                      provider.services.map((service) => (
                        <Badge key={service} tone="teal">
                          {service}
                        </Badge>
                      ))
                    )}
                    {provider.languages.map((lang) => (
                      <Badge key={lang} tone="neutral">
                        {lang}
                      </Badge>
                    ))}
                  </div>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      </Card>

      <Card>
        <CardHeader title="Facilities" subtitle="Synthetic locations." />
        <div className="px-5 py-4">
          {facilities.length === 0 ? (
            <EmptyState title="No facilities yet." />
          ) : (
            <ul className="divide-y divide-ink-100">
              {facilities.map((facility) => (
                <li
                  key={facility.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-2.5"
                >
                  <div>
                    <p className="text-sm text-ink-900">{facility.name}</p>
                    <p className="font-mono text-xs text-ink-500">
                      {facility.code} · {facility.city}
                    </p>
                  </div>
                  <Badge tone="violet">Synthetic</Badge>
                </li>
              ))}
            </ul>
          )}
        </div>
      </Card>

      <CreateProviderModal
        open={showCreate}
        facilities={facilities}
        onClose={() => setShowCreate(false)}
        onCreated={() => {
          setShowCreate(false);
          void load();
        }}
        onError={setActionError}
      />

      <AddServiceModal
        provider={serviceTarget}
        onClose={() => setServiceTarget(null)}
        onAdded={() => {
          setServiceTarget(null);
          void load();
        }}
      />
    </div>
  );
}

function CreateProviderModal({
  open,
  facilities,
  onClose,
  onCreated,
  onError,
}: {
  open: boolean;
  facilities: Array<{ id: number; name: string }>;
  onClose: () => void;
  onCreated: () => void;
  onError: (message: string) => void;
}) {
  const [displayName, setDisplayName] = useState("");
  const [code, setCode] = useState("");
  const [providerType, setProviderType] = useState("CLINICIAN");
  const [specialty, setSpecialty] = useState("");
  const [facilityId, setFacilityId] = useState("");
  const [phone, setPhone] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.createProvider({
        display_name: displayName.trim(),
        code: code.trim().toUpperCase(),
        provider_type: providerType,
        specialty: specialty.trim() || undefined,
        facility_id: facilityId ? Number(facilityId) : undefined,
        phone: phone.trim() || undefined,
        is_active: true,
      });
      setDisplayName("");
      setCode("");
      setSpecialty("");
      setPhone("");
      onCreated();
    } catch (err) {
      const message =
        err instanceof ApiError ? err.message : "Could not create the provider.";
      setError(message);
      onError(message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="New synthetic provider">
      <form onSubmit={submit} className="space-y-4">
        <p className="rounded-lg border border-violet-200 bg-violet-50 px-3 py-2 text-xs text-violet-900">
          Providers created here are marked synthetic. Do not enter a real
          clinician&apos;s name or contact details.
        </p>

        <Field label="Display name" htmlFor="provider-name">
          <input
            id="provider-name"
            required
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            className={inputClass}
            placeholder="Synthetic Cardiology Service D"
          />
        </Field>

        <Field label="Code" htmlFor="provider-code">
          <input
            id="provider-code"
            required
            value={code}
            onChange={(event) => setCode(event.target.value)}
            className={inputClass}
            placeholder="PRV-CARD-002"
          />
        </Field>

        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Type" htmlFor="provider-type">
            <select
              id="provider-type"
              value={providerType}
              onChange={(event) => setProviderType(event.target.value)}
              className={inputClass}
            >
              <option value="CLINICIAN">Clinician</option>
              <option value="LAB">Lab</option>
              <option value="THERAPY">Therapy</option>
            </select>
          </Field>

          <Field label="Specialty" htmlFor="provider-specialty">
            <input
              id="provider-specialty"
              value={specialty}
              onChange={(event) => setSpecialty(event.target.value)}
              className={inputClass}
              placeholder="Cardiology"
            />
          </Field>
        </div>

        <Field label="Facility" htmlFor="provider-facility">
          <select
            id="provider-facility"
            value={facilityId}
            onChange={(event) => setFacilityId(event.target.value)}
            className={inputClass}
          >
            <option value="">None</option>
            {facilities.map((facility) => (
              <option key={facility.id} value={facility.id}>
                {facility.name}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Phone" htmlFor="provider-phone">
          <input
            id="provider-phone"
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
            className={inputClass}
            placeholder="+91-44-0000-0000"
          />
        </Field>

        {error ? <ErrorNotice message={error} /> : null}

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving || !displayName || !code}>
            {saving ? "Creating…" : "Create provider"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

function AddServiceModal({
  provider,
  onClose,
  onAdded,
}: {
  provider: ProviderRecord | null;
  onClose: () => void;
  onAdded: () => void;
}) {
  const [preset, setPreset] = useState(SERVICE_PRESETS[0]!.code);
  const [language, setLanguage] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!provider) return;
    setSaving(true);
    setError(null);
    try {
      const chosen = SERVICE_PRESETS.find((item) => item.code === preset);
      if (chosen) {
        await api.addProviderService(provider.id, {
          service_code: chosen.code,
          service_name: chosen.name,
          service_category: chosen.category,
          is_active: true,
        });
      }
      if (language) {
        await api.addProviderLanguage(provider.id, language);
      }
      onAdded();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not add the service.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={provider !== null}
      onClose={onClose}
      title={`Add to ${provider?.display_name ?? ""}`}
    >
      <form onSubmit={submit} className="space-y-4">
        <Field
          label="Service"
          htmlFor="service-preset"
          hint="Matching only works for services recorded against a provider."
        >
          <select
            id="service-preset"
            value={preset}
            onChange={(event) => setPreset(event.target.value)}
            className={inputClass}
          >
            {SERVICE_PRESETS.map((item) => (
              <option key={item.code} value={item.code}>
                {item.name} ({item.code})
              </option>
            ))}
          </select>
        </Field>

        <Field label="Also record a language (optional)" htmlFor="service-language">
          <select
            id="service-language"
            value={language}
            onChange={(event) => setLanguage(event.target.value)}
            className={inputClass}
          >
            <option value="">None</option>
            <option value="en">English</option>
            <option value="ta">Tamil</option>
            <option value="hi">Hindi</option>
          </select>
        </Field>

        {error ? <ErrorNotice message={error} /> : null}

        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : "Add"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
