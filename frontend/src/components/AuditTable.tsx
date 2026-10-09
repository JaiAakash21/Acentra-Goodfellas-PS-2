"use client";

/** Shared append-only audit log view for the hospital and admin portals. */

import { useCallback, useEffect, useState } from "react";

import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Spinner,
  cn,
  inputClass,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import { formatDateTime, titleCase } from "@/lib/format";
import type { AuditEntry } from "@/types/api";

const ACTIONS = [
  "",
  "LOGIN_SUCCESS",
  "LOGIN_FAILURE",
  "TOKEN_REUSE_DETECTED",
  "PASSWORD_CHANGED",
  "ROLE_CHANGED",
  "USER_CREATED",
  "CASE_CREATED",
  "DOCUMENT_UPLOADED",
  "PIPELINE_STARTED",
  "PIPELINE_COMPLETED",
  "PIPELINE_FAILED",
  "REVIEW_DECISION",
  "TASK_ACTIVATED",
  "TASK_COMPLETED",
  "ACCESS_DENIED",
  "CHAT_ESCALATION",
  "ADMIN_REFERENCE_DATA_CHANGED",
];

export function AuditTable({ title }: { title: string }) {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [action, setAction] = useState("");
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const limit = 50;

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const page = await api.auditLogs({
        action: action || undefined,
        limit,
        offset,
      });
      setEntries(page.items);
      setTotal(page.total);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not load the audit log.",
      );
    } finally {
      setLoading(false);
    }
  }, [action, offset]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <Card>
      <CardHeader
        title={title}
        subtitle={`${total} event${total === 1 ? "" : "s"}. Audit records are append-only — the application never updates or deletes them.`}
        action={
          <select
            value={action}
            onChange={(event) => {
              setAction(event.target.value);
              setOffset(0);
            }}
            className={cn(inputClass, "w-60")}
            aria-label="Filter by action"
          >
            {ACTIONS.map((value) => (
              <option key={value || "all"} value={value}>
                {value ? titleCase(value) : "All actions"}
              </option>
            ))}
          </select>
        }
      />

      <div className="px-5 py-4">
        {loading ? <Spinner label="Loading audit events…" /> : null}
        {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}

        {!loading && entries.length === 0 ? (
          <EmptyState title="No audit events match this filter." />
        ) : null}

        {entries.length > 0 ? (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-ink-200 text-xs uppercase tracking-wide text-ink-500">
                    <th scope="col" className="py-2 pr-4 font-medium">When</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Action</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Actor</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Summary</th>
                    <th scope="col" className="py-2 font-medium">Object</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {entries.map((entry) => (
                    <tr
                      key={entry.id}
                      className={cn(!entry.success && "bg-red-50/60")}
                    >
                      <td className="whitespace-nowrap py-2.5 pr-4 text-xs text-ink-600">
                        {formatDateTime(entry.created_at)}
                      </td>
                      <td className="py-2.5 pr-4">
                        <Badge tone={entry.success ? "neutral" : "red"}>
                          {titleCase(entry.action)}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-4 text-xs text-ink-700">
                        {entry.actor_label ??
                          (entry.actor_user_id
                            ? `user #${entry.actor_user_id}`
                            : "system")}
                        {entry.actor_role ? (
                          <span className="ml-1 text-ink-400">
                            ({entry.actor_role.toLowerCase()})
                          </span>
                        ) : null}
                      </td>
                      <td className="py-2.5 pr-4 text-ink-800">
                        {entry.summary}
                      </td>
                      <td className="py-2.5 font-mono text-xs text-ink-500">
                        {entry.object_type
                          ? `${entry.object_type}#${entry.object_id}`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-4 flex items-center justify-between">
              <p className="text-xs text-ink-500">
                Showing {offset + 1}–{offset + entries.length} of {total}
              </p>
              <div className="flex gap-2">
                <Button
                  variant="secondary"
                  disabled={offset === 0}
                  onClick={() => setOffset(Math.max(0, offset - limit))}
                >
                  Previous
                </Button>
                <Button
                  variant="secondary"
                  disabled={offset + limit >= total}
                  onClick={() => setOffset(offset + limit)}
                >
                  Next
                </Button>
              </div>
            </div>
          </>
        ) : null}
      </div>
    </Card>
  );
}
