"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Spinner,
} from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { ApiError, api } from "@/lib/api";
import { formatDate, taskTypeLabel } from "@/lib/format";
import { pickText, t } from "@/lib/i18n";
import type { TimelineEntry } from "@/types/api";

export default function TimelinePage() {
  return (
    <AppShell allow={["PATIENT"]}>
      <Timeline />
    </AppShell>
  );
}

function Timeline() {
  const { language } = useAuth();
  const [entries, setEntries] = useState<TimelineEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [evidenceFor, setEvidenceFor] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setEntries(await api.myTimeline());
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load your timeline.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const dated = entries.filter((entry) => entry.has_date);
  const undated = entries.filter((entry) => !entry.has_date);

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader
          title={t("timeline", language)}
          subtitle="Everything in your approved plan, in date order."
        />
        <div className="px-5 py-5">
          {loading ? <Spinner label={t("loading", language)} /> : null}
          {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}

          {!loading && !error && entries.length === 0 ? (
            <EmptyState
              title={t("noTasks", language)}
              description="Once the hospital has reviewed your discharge summary, your follow-up items will appear here."
            />
          ) : null}

          {dated.length > 0 ? (
            <ol className="relative space-y-5 border-l-2 border-ink-200 pl-6">
              {dated.map((entry) => (
                <li key={entry.task_id} className="relative">
                  <span
                    aria-hidden
                    className="absolute -left-[1.9rem] top-1.5 h-3 w-3 rounded-full border-2 border-white bg-teal-600"
                  />
                  <p className="text-xs font-semibold uppercase tracking-wide text-teal-800">
                    {formatDate(entry.date)}
                  </p>
                  <p className="mt-1 text-sm font-medium text-ink-900">
                    {pickText(entry.patient_friendly_text, language, entry.title)}
                  </p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs">
                    <Badge tone="neutral">{taskTypeLabel(entry.task_type)}</Badge>
                    {entry.recurrence !== "NONE" ? (
                      <Badge tone="teal">
                        {entry.recurrence.replace(/_/g, " ").toLowerCase()}
                        {entry.recurrence_end_date
                          ? ` until ${formatDate(entry.recurrence_end_date)}`
                          : " · ongoing"}
                      </Badge>
                    ) : null}
                    {entry.status === "COMPLETED" ? (
                      <Badge tone="green">{t("done", language)}</Badge>
                    ) : null}
                    {entry.instruction_id ? (
                      <Button
                        variant="ghost"
                        onClick={() => setEvidenceFor(entry.instruction_id)}
                      >
                        {t("viewEvidence", language)}
                      </Button>
                    ) : null}
                  </div>
                </li>
              ))}
            </ol>
          ) : null}

          {undated.length > 0 ? (
            <div className="mt-6 rounded-lg border border-ink-200 bg-ink-50 p-4">
              <p className="text-sm font-medium text-ink-800">
                Ongoing, with no fixed date
              </p>
              <p className="mt-1 text-xs text-ink-500">
                Your summary did not give a specific date for these, so
                CareBridge has not assumed one.
              </p>
              <ul className="mt-3 space-y-2">
                {undated.map((entry) => (
                  <li key={entry.task_id} className="flex flex-wrap items-center gap-2">
                    <span className="text-sm text-ink-800">
                      {pickText(entry.patient_friendly_text, language, entry.title)}
                    </span>
                    <Badge tone="neutral">{taskTypeLabel(entry.task_type)}</Badge>
                    {entry.instruction_id ? (
                      <Button
                        variant="ghost"
                        onClick={() => setEvidenceFor(entry.instruction_id)}
                      >
                        {t("viewEvidence", language)}
                      </Button>
                    ) : null}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>
      </Card>

      <EvidenceInspector
        instructionId={evidenceFor}
        open={evidenceFor !== null}
        onClose={() => setEvidenceFor(null)}
      />
    </div>
  );
}
