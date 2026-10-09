"use client";

/**
 * Review queue.
 *
 * Every decision here is a human one and every button calls a real endpoint.
 * The panel shows exactly why the deterministic gate flagged an item, the
 * quote it was based on, and what the extractor captured — so a reviewer is
 * deciding on evidence, not on a model's say-so.
 */

import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Field,
  Spinner,
  cn,
  inputClass,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import { formatDate, reasonLabel } from "@/lib/format";
import type { Review, ReviewStatus } from "@/types/api";

const EDITABLE_FIELDS: Record<string, Array<{ key: string; label: string }>> = {
  MEDICATION: [
    { key: "dose_text", label: "Dose" },
    { key: "frequency_text", label: "Frequency" },
    { key: "timing_text", label: "Timing" },
    { key: "duration_text", label: "Duration" },
    { key: "route", label: "Route" },
    { key: "special_note", label: "Note" },
  ],
  APPOINTMENT: [
    { key: "specialty_text", label: "Specialty" },
    { key: "clinician_text", label: "Clinician" },
    { key: "location_text", label: "Location" },
    { key: "purpose", label: "Purpose" },
  ],
  REFERRAL: [
    { key: "specialty_text", label: "Specialty" },
    { key: "location_text", label: "Location" },
    { key: "purpose", label: "Purpose" },
  ],
  TEST: [
    { key: "test_name", label: "Test name" },
    { key: "preparation_text", label: "Preparation" },
    { key: "location_text", label: "Location" },
  ],
  WARNING_SIGN: [{ key: "action_text", label: "What to do" }],
};

export default function ReviewQueuePage() {
  return (
    <AppShell allow={["HOSPITAL_AUTHORITY", "ADMIN"]}>
      <Suspense fallback={<Spinner label="Loading review queue…" />}>
        <ReviewQueue />
      </Suspense>
    </AppShell>
  );
}

function ReviewQueue() {
  const searchParams = useSearchParams();
  const caseFilter = searchParams.get("case");
  const focusId = searchParams.get("focus");

  const [reviews, setReviews] = useState<Review[]>([]);
  const [status, setStatus] = useState<ReviewStatus | "">("OPEN");
  const [selectedId, setSelectedId] = useState<number | null>(
    focusId ? Number(focusId) : null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [evidenceFor, setEvidenceFor] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const page = await api.listReviews({
        status: status || undefined,
        case_id: caseFilter ? Number(caseFilter) : undefined,
        limit: 100,
      });
      setReviews(page.items);
      setSelectedId((current) => {
        if (current && page.items.some((r) => r.id === current)) return current;
        return page.items[0]?.id ?? null;
      });
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not load the review queue.",
      );
    } finally {
      setLoading(false);
    }
  }, [status, caseFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const selected = useMemo(
    () => reviews.find((review) => review.id === selectedId) ?? null,
    [reviews, selectedId],
  );

  return (
    <div className="space-y-5">
      <Card>
        <CardHeader
          title="Review queue"
          subtitle="Items the deterministic safety gate would not clear on its own. Nothing here is visible to a patient yet."
          action={
            <select
              value={status}
              onChange={(event) =>
                setStatus(event.target.value as ReviewStatus | "")
              }
              className={cn(inputClass, "w-56")}
              aria-label="Filter by status"
            >
              <option value="OPEN">Open</option>
              <option value="">All statuses</option>
              <option value="APPROVED">Approved</option>
              <option value="EDIT_APPROVED">Edit-approved</option>
              <option value="REJECTED">Rejected</option>
              <option value="CLARIFICATION_REQUESTED">
                Clarification requested
              </option>
            </select>
          }
        />
      </Card>

      {error ? <ErrorNotice message={error} onRetry={() => void load()} /> : null}
      {loading ? <Spinner label="Loading review queue…" /> : null}

      {!loading && reviews.length === 0 ? (
        <Card>
          <EmptyState
            title="Nothing to review"
            description="Every extracted instruction in scope has either passed the safety gate or already been decided."
          />
        </Card>
      ) : null}

      {reviews.length > 0 ? (
        <div className="grid gap-5 lg:grid-cols-[22rem_minmax(0,1fr)]">
          <Card className="h-fit">
            <div className="max-h-[36rem] overflow-y-auto">
              <ul className="divide-y divide-ink-100">
                {reviews.map((review) => (
                  <li key={review.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedId(review.id)}
                      className={cn(
                        "w-full px-4 py-3 text-left transition",
                        review.id === selectedId
                          ? "bg-teal-50"
                          : "hover:bg-ink-50",
                      )}
                      aria-current={review.id === selectedId ? "true" : undefined}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="min-w-0 truncate text-sm font-medium text-ink-900">
                          {review.instruction?.title ?? "Assistant escalation"}
                        </p>
                        <Badge
                          tone={
                            review.status === "OPEN"
                              ? "amber"
                              : review.status === "REJECTED"
                                ? "red"
                                : "green"
                          }
                        >
                          {review.status === "OPEN"
                            ? "open"
                            : review.status.replace(/_/g, " ").toLowerCase()}
                        </Badge>
                      </div>
                      <p className="mt-0.5 line-clamp-2 text-xs text-ink-600">
                        {review.review_reason}
                      </p>
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {review.reason_codes.slice(0, 2).map((code) => (
                          <span
                            key={code}
                            className="rounded bg-ink-100 px-1.5 py-0.5 text-[0.65rem] text-ink-600"
                          >
                            {reasonLabel(code)}
                          </span>
                        ))}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          </Card>

          {selected ? (
            <ReviewDetail
              key={selected.id}
              review={selected}
              onDecided={() => void load()}
              onInspectEvidence={setEvidenceFor}
            />
          ) : null}
        </div>
      ) : null}

      <EvidenceInspector
        instructionId={evidenceFor}
        open={evidenceFor !== null}
        onClose={() => setEvidenceFor(null)}
      />
    </div>
  );
}

function ReviewDetail({
  review,
  onDecided,
  onInspectEvidence,
}: {
  review: Review;
  onDecided: () => void;
  onInspectEvidence: (instructionId: number) => void;
}) {
  const instruction = review.instruction;
  const instructionType = instruction?.instruction_type ?? "";
  const editable = EDITABLE_FIELDS[instructionType] ?? [];

  const [notes, setNotes] = useState("");
  const [assignedDate, setAssignedDate] = useState("");
  const [assignedDateReason, setAssignedDateReason] = useState("");
  const [clarification, setClarification] = useState("");
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [mode, setMode] = useState<"approve" | "edit" | "reject" | "clarify">(
    "approve",
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const payload = (instruction?.payload ?? {}) as Record<string, unknown>;
  const decided = review.status !== "OPEN";

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      if (mode === "approve") {
        await api.approveReview(review.id, {
          notes: notes || undefined,
          assigned_date: assignedDate || undefined,
          assigned_date_reason: assignedDateReason || undefined,
        });
      } else if (mode === "edit") {
        const cleaned: Record<string, string | null> = {};
        for (const [key, value] of Object.entries(edits)) {
          if (value.trim() !== "") cleaned[key] = value.trim();
        }
        if (Object.keys(cleaned).length === 0) {
          throw new ApiError(
            422,
            "VALIDATION_FAILED",
            "Change at least one field, or use Approve as-is instead.",
          );
        }
        await api.editApproveReview(review.id, {
          edits: cleaned,
          notes: notes || undefined,
          assigned_date: assignedDate || undefined,
          assigned_date_reason: assignedDateReason || undefined,
        });
      } else if (mode === "reject") {
        if (!notes.trim()) {
          throw new ApiError(
            422,
            "VALIDATION_FAILED",
            "A rejection needs a reason.",
          );
        }
        await api.rejectReview(review.id, notes.trim());
      } else {
        if (!clarification.trim()) {
          throw new ApiError(
            422,
            "VALIDATION_FAILED",
            "Say what needs clarifying.",
          );
        }
        await api.requestClarification(
          review.id,
          clarification.trim(),
          notes || undefined,
        );
      }
      onDecided();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not record the decision.",
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card>
      <CardHeader
        title={instruction?.title ?? "Assistant escalation"}
        subtitle={`Review #${review.id} · ${review.source.replace(/_/g, " ").toLowerCase()}`}
        action={
          instruction ? (
            <Button
              variant="secondary"
              onClick={() => onInspectEvidence(instruction.id)}
            >
              Inspect evidence
            </Button>
          ) : null
        }
      />

      <div className="space-y-5 px-5 py-5">
        <section className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3">
          <p className="text-sm font-medium text-amber-900">
            Why this was flagged
          </p>
          <p className="mt-1 text-sm text-amber-900">{review.review_reason}</p>
          <ul className="mt-2 flex flex-wrap gap-1.5">
            {review.reason_codes.map((code) => (
              <li key={code}>
                <Badge tone="amber">{reasonLabel(code)}</Badge>
              </li>
            ))}
          </ul>
          {review.triggered_rule ? (
            <p className="mt-2 font-mono text-xs text-amber-800">
              rule: {review.triggered_rule}
            </p>
          ) : null}
        </section>

        {review.source_evidence_quote ? (
          <section>
            <p className="text-xs font-semibold uppercase tracking-wide text-ink-500">
              Source wording
            </p>
            <p className="mt-1.5 rounded-lg border border-ink-200 bg-ink-50 px-3.5 py-2.5 font-mono text-sm text-ink-800">
              {review.source_evidence_quote}
            </p>
          </section>
        ) : null}

        {Object.keys(payload).length > 0 ? (
          <section>
            <p className="text-xs font-semibold uppercase tracking-wide text-ink-500">
              What the extractor captured
            </p>
            <dl className="mt-1.5 grid gap-x-6 gap-y-1 sm:grid-cols-2">
              {Object.entries(payload).map(([key, value]) => (
                <div key={key} className="flex gap-2 text-sm">
                  <dt className="text-ink-500">{key.replace(/_/g, " ")}</dt>
                  <dd
                    className={cn(
                      value === null || value === ""
                        ? "italic text-ink-400"
                        : "text-ink-800",
                    )}
                  >
                    {value === null || value === ""
                      ? "not stated"
                      : String(value)}
                  </dd>
                </div>
              ))}
            </dl>
            <p className="mt-2 text-xs text-ink-500">
              Fields marked &ldquo;not stated&rdquo; were absent from the
              document. CareBridge did not fill them in.
            </p>
          </section>
        ) : null}

        {instruction ? (
          <section className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
            <div className="flex gap-2">
              <span className="text-ink-500">Resolved date</span>
              <span className="text-ink-800">
                {instruction.resolved_date
                  ? formatDate(instruction.resolved_date)
                  : "none"}
              </span>
            </div>
            <div className="flex gap-2">
              <span className="text-ink-500">Date method</span>
              <span className="text-ink-800">
                {instruction.date_resolution_method
                  .replace(/_/g, " ")
                  .toLowerCase()}
              </span>
            </div>
            {instruction.original_date_text ? (
              <div className="flex gap-2">
                <span className="text-ink-500">Original date text</span>
                <span className="font-mono text-ink-800">
                  {instruction.original_date_text}
                </span>
              </div>
            ) : null}
            <div className="flex gap-2">
              <span className="text-ink-500">Confidence</span>
              <span className="text-ink-800">
                {instruction.model_confidence?.toFixed(2) ?? "—"}
              </span>
            </div>
          </section>
        ) : null}

        {decided ? (
          <section className="rounded-lg border border-ink-200 bg-ink-50 px-4 py-3">
            <p className="text-sm font-medium text-ink-900">
              Decided: {review.status.replace(/_/g, " ").toLowerCase()}
            </p>
            {review.decision_notes ? (
              <p className="mt-1 text-sm text-ink-700">
                {review.decision_notes}
              </p>
            ) : null}
            {review.assigned_date ? (
              <p className="mt-1 text-xs text-ink-600">
                Date set to {formatDate(review.assigned_date)} —{" "}
                {review.assigned_date_reason}
              </p>
            ) : null}
            {review.reviewer_edits ? (
              <p className="mt-1 text-xs text-ink-600">
                Edited: {Object.keys(review.reviewer_edits).join(", ")}
              </p>
            ) : null}
            {review.clarification_request ? (
              <p className="mt-1 text-xs text-ink-600">
                Clarification asked: {review.clarification_request}
              </p>
            ) : null}
          </section>
        ) : (
          <section className="space-y-4 border-t border-ink-200 pt-4">
            <div
              className="flex flex-wrap gap-1.5"
              role="group"
              aria-label="Decision type"
            >
              {(
                [
                  ["approve", "Approve as-is"],
                  ["edit", "Correct and approve"],
                  ["reject", "Reject"],
                  ["clarify", "Request clarification"],
                ] as const
              ).map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  onClick={() => setMode(value)}
                  aria-pressed={mode === value}
                  className={cn(
                    "rounded-full px-3 py-1.5 text-xs font-medium transition",
                    mode === value
                      ? "bg-teal-700 text-white"
                      : "bg-ink-100 text-ink-700 hover:bg-ink-200",
                  )}
                >
                  {label}
                </button>
              ))}
            </div>

            {mode === "edit" ? (
              editable.length > 0 ? (
                <div className="grid gap-3 sm:grid-cols-2">
                  {editable.map((field) => (
                    <Field
                      key={field.key}
                      label={field.label}
                      htmlFor={`edit-${field.key}`}
                      hint={
                        payload[field.key]
                          ? `Currently: ${String(payload[field.key])}`
                          : "Currently not stated"
                      }
                    >
                      <input
                        id={`edit-${field.key}`}
                        value={edits[field.key] ?? ""}
                        onChange={(event) =>
                          setEdits((prev) => ({
                            ...prev,
                            [field.key]: event.target.value,
                          }))
                        }
                        className={inputClass}
                        placeholder="Leave blank to keep as-is"
                      />
                    </Field>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-ink-600">
                  This instruction type has no editable fields. Use approve or
                  reject instead.
                </p>
              )
            ) : null}

            {mode === "approve" || mode === "edit" ? (
              <div className="grid gap-3 sm:grid-cols-2">
                <Field
                  label="Assign a date (optional)"
                  htmlFor="assigned-date"
                  hint="Use this when the document gave no usable date."
                >
                  <input
                    id="assigned-date"
                    type="date"
                    value={assignedDate}
                    onChange={(event) => setAssignedDate(event.target.value)}
                    className={inputClass}
                  />
                </Field>
                <Field
                  label="Reason for the date"
                  htmlFor="assigned-reason"
                  hint="Required whenever you set a date, so the plan records who decided it."
                >
                  <input
                    id="assigned-reason"
                    value={assignedDateReason}
                    onChange={(event) =>
                      setAssignedDateReason(event.target.value)
                    }
                    className={inputClass}
                    placeholder="e.g. Clinic confirmed this slot"
                  />
                </Field>
              </div>
            ) : null}

            {mode === "clarify" ? (
              <Field
                label="What needs clarifying?"
                htmlFor="clarification"
                hint="The item stays hidden from the patient until it is resolved."
              >
                <textarea
                  id="clarification"
                  value={clarification}
                  onChange={(event) => setClarification(event.target.value)}
                  rows={3}
                  className={inputClass}
                  placeholder="e.g. Which dose was intended for the evening?"
                />
              </Field>
            ) : null}

            <Field
              label={mode === "reject" ? "Reason for rejection" : "Notes (optional)"}
              htmlFor="notes"
            >
              <textarea
                id="notes"
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                rows={2}
                className={inputClass}
                placeholder={
                  mode === "reject"
                    ? "Why should this not reach the patient?"
                    : "Anything worth recording with this decision"
                }
              />
            </Field>

            {error ? <ErrorNotice message={error} /> : null}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs text-ink-500">
                Approving makes this visible to the patient. The original
                extraction and its evidence are kept unchanged.
              </p>
              <Button
                onClick={() => void submit()}
                disabled={busy}
                variant={mode === "reject" ? "danger" : "primary"}
              >
                {busy ? "Saving…" : "Record decision"}
              </Button>
            </div>
          </section>
        )}
      </div>
    </Card>
  );
}
