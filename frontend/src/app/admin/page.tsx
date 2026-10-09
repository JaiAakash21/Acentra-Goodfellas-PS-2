"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/AppShell";
import {
  Badge,
  Card,
  CardHeader,
  ErrorNotice,
  Spinner,
  StatTile,
  SyntheticBanner,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import { titleCase } from "@/lib/format";
import type { SystemHealth } from "@/types/api";

export default function AdminOverviewPage() {
  return (
    <AppShell allow={["ADMIN"]}>
      <AdminOverview />
    </AppShell>
  );
}

function AdminOverview() {
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setHealth(await api.systemHealth());
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not load system health.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <Spinner label="Loading system health…" />;
  if (error) return <ErrorNotice message={error} onRetry={() => void load()} />;
  if (!health) return null;

  const engineDegraded = health.extraction_engine !== "gemini";

  return (
    <div className="space-y-5">
      <SyntheticBanner />

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title="Runtime" />
          <div className="space-y-3 px-5 py-4">
            <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink-500">
                  Environment
                </dt>
                <dd className="mt-0.5 text-sm text-ink-900">
                  {health.environment}
                </dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink-500">
                  Database
                </dt>
                <dd className="mt-0.5 text-sm text-ink-900">
                  MySQL {health.database.server_version}
                </dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink-500">
                  Schema
                </dt>
                <dd className="mt-0.5 font-mono text-sm text-ink-900">
                  {health.database.database}
                </dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink-500">
                  Storage engine
                </dt>
                <dd className="mt-0.5 text-sm text-ink-900">
                  {health.database.default_storage_engine}
                </dd>
              </div>
            </dl>

            <div
              className={
                engineDegraded
                  ? "rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5"
                  : "rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5"
              }
            >
              <p className="flex items-center gap-2 text-sm font-medium">
                <Badge tone={engineDegraded ? "amber" : "green"}>
                  {health.extraction_engine}
                </Badge>
                <span className={engineDegraded ? "text-amber-900" : "text-emerald-900"}>
                  Extraction engine
                </span>
              </p>
              <p
                className={
                  engineDegraded
                    ? "mt-1 text-xs text-amber-800"
                    : "mt-1 text-xs text-emerald-800"
                }
              >
                {health.extraction_engine === "heuristic"
                  ? "Running the deterministic offline extractor. Its output is marked low confidence, so more items go to human review. This is a development aid and is refused in production."
                  : health.extraction_engine === "unavailable"
                    ? "No Gemini key is configured and the heuristic fallback is disabled. Pipeline runs will stop safely rather than produce partial clinical data."
                    : "Gemini extraction is configured and in use."}
              </p>
            </div>
          </div>
        </Card>

        <Card>
          <CardHeader title="Row counts" subtitle="Live from MySQL." />
          <div className="grid grid-cols-2 gap-3 px-5 py-4 sm:grid-cols-3">
            {Object.entries(health.row_counts).map(([label, value]) => (
              <StatTile key={label} label={titleCase(label)} value={value} />
            ))}
          </div>
        </Card>
      </div>

      <Card>
        <CardHeader title="Manage" />
        <div className="grid gap-3 px-5 py-4 sm:grid-cols-3">
          {[
            {
              href: "/admin/users",
              title: "Users & roles",
              body: "Create accounts, change roles, manage hospital scope.",
            },
            {
              href: "/admin/directory",
              title: "Provider directory",
              body: "Synthetic facilities, providers, services and languages.",
            },
            {
              href: "/admin/audit",
              title: "Audit & security",
              body: "Append-only event history across the system.",
            },
          ].map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="rounded-lg border border-ink-200 px-4 py-3 transition hover:border-teal-300 hover:bg-teal-50"
            >
              <p className="text-sm font-semibold text-ink-900">{item.title}</p>
              <p className="mt-1 text-xs text-ink-600">{item.body}</p>
            </Link>
          ))}
        </div>
      </Card>

      <p className="text-xs text-ink-500">{health.notice}</p>
    </div>
  );
}
