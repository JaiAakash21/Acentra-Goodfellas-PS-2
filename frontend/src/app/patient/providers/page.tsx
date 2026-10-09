"use client";

/**
 * Provider finder.
 *
 * Results come from the synthetic directory in MySQL. The page shows why each
 * candidate matched and never implies a booking, an availability, or a
 * recommendation.
 */

import { useState } from "react";

import { AppShell } from "@/components/AppShell";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Field,
  Spinner,
  inputClass,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import type { ProviderMatchResponse } from "@/types/api";

const QUICK_SEARCHES = [
  "Lipid profile",
  "Fasting blood glucose",
  "ECG",
  "Cardiology review",
  "Physiotherapy",
  "X-ray",
];

export default function ProviderFinderPage() {
  return (
    <AppShell allow={["PATIENT"]}>
      <ProviderFinder />
    </AppShell>
  );
}

function ProviderFinder() {
  const [serviceText, setServiceText] = useState("");
  const [city, setCity] = useState("");
  const [language, setLanguage] = useState("");
  const [result, setResult] = useState<ProviderMatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const search = async (text: string) => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      setResult(
        await api.matchProviders({
          service_text: text.trim(),
          city: city.trim() || undefined,
          language: language || undefined,
          limit: 10,
        }),
      );
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not search the directory.",
      );
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader
          title="Find care"
          subtitle="Search the synthetic provider directory for a follow-up need."
        />
        <div className="space-y-4 px-5 py-4">
          <form
            onSubmit={(event) => {
              event.preventDefault();
              void search(serviceText);
            }}
            className="grid gap-3 sm:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_auto] sm:items-end"
          >
            <Field label="What do you need?" htmlFor="service">
              <input
                id="service"
                value={serviceText}
                onChange={(event) => setServiceText(event.target.value)}
                placeholder="e.g. Lipid profile"
                className={inputClass}
              />
            </Field>
            <Field label="City" htmlFor="city">
              <input
                id="city"
                value={city}
                onChange={(event) => setCity(event.target.value)}
                placeholder="Any"
                className={inputClass}
              />
            </Field>
            <Field label="Language" htmlFor="language">
              <select
                id="language"
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                className={inputClass}
              >
                <option value="">Any</option>
                <option value="en">English</option>
                <option value="ta">Tamil</option>
                <option value="hi">Hindi</option>
              </select>
            </Field>
            <Button type="submit" disabled={loading || !serviceText.trim()}>
              Search
            </Button>
          </form>

          <div className="flex flex-wrap gap-1.5">
            {QUICK_SEARCHES.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => {
                  setServiceText(item);
                  void search(item);
                }}
                className="rounded-full border border-ink-200 px-3 py-1 text-xs text-ink-600 hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800"
              >
                {item}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {error ? <ErrorNotice message={error} /> : null}
      {loading ? <Spinner label="Searching the directory…" /> : null}

      {result ? (
        <Card>
          <CardHeader
            title={`${result.candidates.length} match${result.candidates.length === 1 ? "" : "es"}`}
            subtitle={
              result.service_codes.length > 0
                ? `Matched on service code: ${result.service_codes.join(", ")}`
                : undefined
            }
          />
          <div className="px-5 py-4">
            <p className="mb-4 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              {result.disclaimer}
            </p>

            {result.candidates.length === 0 ? (
              <EmptyState
                title="No provider in the directory offers this"
                description={
                  result.note ??
                  "Nothing was invented to fill the gap. Ask your care team where to go."
                }
              />
            ) : (
              <ul className="space-y-3">
                {result.candidates.map((candidate) => (
                  <li
                    key={candidate.provider_id}
                    className="rounded-lg border border-ink-200 px-4 py-3"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-ink-900">
                          {candidate.provider_name}
                        </p>
                        <p className="mt-0.5 text-xs text-ink-600">
                          {[
                            candidate.specialty,
                            candidate.facility_name,
                            candidate.facility_city,
                          ]
                            .filter(Boolean)
                            .join(" · ")}
                        </p>
                        {candidate.facility_address ? (
                          <p className="mt-0.5 text-xs text-ink-500">
                            {candidate.facility_address}
                          </p>
                        ) : null}
                        {candidate.phone ? (
                          <p className="mt-0.5 font-mono text-xs text-ink-600">
                            {candidate.phone}
                          </p>
                        ) : null}
                      </div>
                      <div className="flex shrink-0 flex-wrap gap-1.5">
                        <Badge tone="violet">Synthetic</Badge>
                        {candidate.languages.map((lang) => (
                          <Badge key={lang} tone="neutral">
                            {lang}
                          </Badge>
                        ))}
                      </div>
                    </div>

                    <div className="mt-2.5 border-t border-ink-100 pt-2.5">
                      <p className="text-xs font-medium text-ink-500">
                        Why this appeared
                      </p>
                      <ul className="mt-1 space-y-0.5">
                        {candidate.match_reasons.map((reason, index) => (
                          <li key={index} className="text-xs text-ink-600">
                            • {reason}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
