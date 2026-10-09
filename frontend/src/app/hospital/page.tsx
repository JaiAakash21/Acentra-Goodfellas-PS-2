"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import {
  Badge,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Spinner,
  StatTile,
  SyntheticBanner,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { CaseMetrics, CaseSummary, Review } from "@/types/api";

const STATUS_TONE: Record<
  string,
  "neutral" | "teal" | "amber" | "red" | "green"
> = {
  CREATED: "neutral",
  DOCUMENT_UPLOADED: "neutral",
  PROCESSING: "teal",
  NEEDS_REVIEW: "amber",
  PLAN_ACTIVE: "green",
  FAILED: "red",
  CLOSED: "neutral",
};

export default function HospitalDashboardPage() {
  return (
    <AppShell allow={["HOSPITAL_AUTHORITY", "ADMIN"]}>
      <HospitalDashboard />
    </AppShell>
  );
}

function HospitalDashboard() {
  const [metrics, setMetrics] = useState<CaseMetrics | null>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [metricsData, caseData, reviewData] = await Promise.all([
        api.caseMetrics(),
        api.listCases({ limit: 6 }),
        api.listReviews({ status: "OPEN", limit: 6 }),
      ]);
      setMetrics(metricsData);
      setCases(caseData.items);
      setReviews(reviewData.items);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not load the dashboard.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <Spinner label="Loading dashboard…" />;
  if (error) return <ErrorNotice message={error} onRetry={() => void load()} />;

  return (
    <div className="space-y-5">
      <SyntheticBanner />

      {metrics ? (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <StatTile label="Cases" value={metrics.total_cases} />
          <StatTile label="Patients" value={metrics.patients} />
          <StatTile
            label="Needs review"
            value={metrics.needs_review}
            tone="amber"
          />
          <StatTile
            label="Open items"
            value={metrics.open_reviews}
            tone="amber"
          />
          <StatTile
            label="Plans active"
            value={metrics.plan_active}
            tone="green"
          />
          <StatTile label="Active tasks" value={metrics.active_tasks} tone="teal" />
        </div>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader
            title="Recent cases"
            action={
              <Link
                href="/hospital/cases"
                className="text-sm font-medium text-teal-800 hover:underline"
              >
                View all
              </Link>
            }
          />
          <div className="px-5 py-4">
            {cases.length === 0 ? (
              <EmptyState
                title="No cases yet"
                description="Create a synthetic case and upload a discharge summary to begin."
              />
            ) : (
              <ul className="divide-y divide-ink-100">
                {cases.map((entry) => (
                  <li key={entry.id}>
                    <Link
                      href={`/hospital/cases/${entry.id}`}
                      className="flex items-start justify-between gap-3 py-3 transition hover:bg-ink-50"
                    >
                      <div className="min-w-0">
                        <p className="font-mono text-sm font-medium text-ink-900">
                          {entry.case_reference}
                        </p>
                        <p className="mt-0.5 truncate text-sm text-ink-600">
                          {entry.patient?.full_name ?? "Unknown patient"}
                          {entry.patient?.synthetic_mrn
                            ? ` · ${entry.patient.synthetic_mrn}`
                            : ""}
                        </p>
                        <p className="mt-0.5 text-xs text-ink-500">
                          Discharged {formatDate(entry.discharge_date)}
                        </p>
                      </div>
                      <Badge tone={STATUS_TONE[entry.status] ?? "neutral"}>
                        {entry.status.replace(/_/g, " ").toLowerCase()}
                      </Badge>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader
            title="Waiting for a clinician"
            subtitle="Items the safety gate could not clear automatically."
            action={
              <Link
                href="/hospital/reviews"
                className="text-sm font-medium text-teal-800 hover:underline"
              >
                Review queue
              </Link>
            }
          />
          <div className="px-5 py-4">
            {reviews.length === 0 ? (
              <EmptyState title="Nothing is waiting for review." />
            ) : (
              <ul className="divide-y divide-ink-100">
                {reviews.map((review) => (
                  <li key={review.id} className="py-3">
                    <Link
                      href={`/hospital/reviews?focus=${review.id}`}
                      className="block"
                    >
                      <p className="text-sm font-medium text-ink-900">
                        {review.instruction?.title ?? "Assistant escalation"}
                      </p>
                      <p className="mt-0.5 text-xs text-ink-600">
                        {review.review_reason}
                      </p>
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {review.reason_codes.slice(0, 3).map((code) => (
                          <Badge key={code} tone="amber">
                            {code.replace(/_/g, " ").toLowerCase()}
                          </Badge>
                        ))}
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
