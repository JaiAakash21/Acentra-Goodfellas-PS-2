"use client";

/**
 * Case workspace.
 *
 * Upload a summary, run the pipeline, and inspect what the agents produced.
 * The pipeline panel shows the real persisted stage and engine, including a
 * failure reason when a run stopped safely without creating anything.
 */

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  Modal,
  Spinner,
  StatTile,
  cn,
} from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import {
  fileSize,
  formatDate,
  formatDateTime,
  reasonLabel,
  taskTypeLabel,
} from "@/lib/format";
import type {
  AgentRun,
  CaseTask,
  CaseDocument,
  CaseDocumentDetail,
  CaseSummary,
  Instruction,
} from "@/types/api";

export default function CaseDetailPage() {
  return (
    <AppShell allow={["HOSPITAL_AUTHORITY", "ADMIN"]}>
      <CaseWorkspace />
    </AppShell>
  );
}

function CaseWorkspace() {
  const params = useParams<{ caseId: string }>();
  const caseId = Number(params.caseId);

  const [caseData, setCaseData] = useState<CaseSummary | null>(null);
  const [documents, setDocuments] = useState<CaseDocument[]>([]);
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [instructions, setInstructions] = useState<Instruction[]>([]);
  const [tasks, setTasks] = useState<CaseTask[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [taskRefreshError, setTaskRefreshError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [running, setRunning] = useState(false);
  const [refreshingTasks, setRefreshingTasks] = useState(false);
  const [preview, setPreview] = useState<CaseDocumentDetail | null>(null);
  const [evidenceFor, setEvidenceFor] = useState<number | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const load = useCallback(async () => {
    if (!Number.isFinite(caseId)) return;
    setLoading(true);
    setError(null);
    try {
      const [caseInfo, docs, runList, instructionList, taskList] =
        await Promise.all([
          api.getCase(caseId),
          api.listDocuments(caseId),
          api.listRuns(caseId),
          api.caseInstructions(caseId),
          api.caseTasks(caseId),
        ]);
      setCaseData(caseInfo);
      setDocuments(docs);
      setRuns(runList);
      setInstructions(instructionList);
      setTasks(taskList);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load the case.",
      );
    } finally {
      setLoading(false);
    }
  }, [caseId]);

  useEffect(() => {
    void load();
  }, [load]);

  const refreshTasks = useCallback(async () => {
    if (!Number.isFinite(caseId)) return;
    setRefreshingTasks(true);
    try {
      setTasks(await api.caseTasks(caseId));
      setTaskRefreshError(null);
    } catch (err) {
      setTaskRefreshError(
        err instanceof ApiError
          ? err.message
          : "Could not refresh patient task completion status.",
      );
    } finally {
      setRefreshingTasks(false);
    }
  }, [caseId]);

  useEffect(() => {
    if (!Number.isFinite(caseId)) return;
    const interval = window.setInterval(() => {
      void refreshTasks();
    }, 15_000);
    return () => window.clearInterval(interval);
  }, [caseId, refreshTasks]);

  const onUpload = async (file: File) => {
    setUploading(true);
    setActionError(null);
    try {
      await api.uploadDocument(caseId, file);
      await load();
    } catch (err) {
      setActionError(
        err instanceof ApiError ? err.message : "Could not upload the file.",
      );
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const onRunPipeline = async (force = false) => {
    setRunning(true);
    setActionError(null);
    try {
      await api.startPipeline(caseId, undefined, force);
      await load();
    } catch (err) {
      setActionError(
        err instanceof ApiError
          ? err.message
          : "The pipeline could not be started.",
      );
    } finally {
      setRunning(false);
    }
  };

  const openPreview = async (documentId: number) => {
    try {
      setPreview(await api.getDocument(caseId, documentId));
    } catch (err) {
      setActionError(
        err instanceof ApiError ? err.message : "Could not load the document.",
      );
    }
  };

  if (loading) return <Spinner label="Loading case…" />;
  if (error) return <ErrorNotice message={error} onRetry={() => void load()} />;
  if (!caseData) return null;

  const latestRun = runs[0] ?? null;
  const flagged = instructions.filter((i) => i.requires_review);
  const safe = instructions.filter((i) => !i.requires_review);
  const activeTasks = tasks.filter((task) => task.is_active);

  return (
    <div className="space-y-5">
      <nav className="text-sm text-ink-500">
        <Link href="/hospital/cases" className="hover:underline">
          Cases
        </Link>
        <span aria-hidden> / </span>
        <span className="font-mono text-ink-800">{caseData.case_reference}</span>
      </nav>

      <Card>
        <div className="flex flex-wrap items-start justify-between gap-4 px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="font-mono text-lg font-semibold text-ink-900">
                {caseData.case_reference}
              </h1>
              <Badge tone="violet">Synthetic</Badge>
              <Badge tone="neutral">
                {caseData.status.replace(/_/g, " ").toLowerCase()}
              </Badge>
            </div>
            <dl className="mt-2 flex flex-wrap gap-x-6 gap-y-1 text-sm">
              <div className="flex gap-1.5">
                <dt className="text-ink-500">Patient</dt>
                <dd className="text-ink-800">
                  {caseData.patient?.full_name ?? "—"}
                </dd>
              </div>
              <div className="flex gap-1.5">
                <dt className="text-ink-500">MRN</dt>
                <dd className="font-mono text-ink-800">
                  {caseData.patient?.synthetic_mrn ?? "—"}
                </dd>
              </div>
              <div className="flex gap-1.5">
                <dt className="text-ink-500">Discharged</dt>
                <dd className="text-ink-800">
                  {formatDate(caseData.discharge_date)}
                </dd>
              </div>
              <div className="flex gap-1.5">
                <dt className="text-ink-500">Department</dt>
                <dd className="text-ink-800">{caseData.department ?? "—"}</dd>
              </div>
            </dl>
            {caseData.primary_diagnosis_text ? (
              <p className="mt-2 text-sm text-ink-700">
                <span className="text-ink-500">Diagnosis: </span>
                {caseData.primary_diagnosis_text}
              </p>
            ) : null}
            {caseData.discharge_date === null ? (
              <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                This summary does not state a discharge date, so relative
                timings like &ldquo;after 2 weeks&rdquo; cannot be resolved.
                CareBridge has not assumed a date — those items are in the
                review queue for a clinician to set.
              </p>
            ) : null}
          </div>
        </div>
      </Card>

      {actionError ? <ErrorNotice message={actionError} /> : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader
            title="Discharge summary"
            subtitle="Accepted formats: .txt and .pdf, up to 10 MB."
          />
          <div className="space-y-3 px-5 py-4">
            <div className="flex flex-wrap items-center gap-2">
              <input
                ref={fileRef}
                type="file"
                accept=".txt,.pdf,text/plain,application/pdf"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) void onUpload(file);
                }}
                disabled={uploading}
                className="block w-full text-sm text-ink-600 file:mr-3 file:rounded-lg file:border-0 file:bg-teal-700 file:px-3.5 file:py-2 file:text-sm file:font-medium file:text-white hover:file:bg-teal-800 disabled:opacity-60"
              />
              {uploading ? <Spinner label="Uploading…" /> : null}
            </div>

            {documents.length === 0 ? (
              <EmptyState title="No summary uploaded yet." />
            ) : (
              <ul className="divide-y divide-ink-100">
                {documents.map((document) => (
                  <li
                    key={document.id}
                    className="flex flex-wrap items-center justify-between gap-2 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-ink-900">
                        {document.original_filename}
                      </p>
                      <p className="text-xs text-ink-500">
                        {fileSize(document.size_bytes)} ·{" "}
                        {document.text_extraction_method}
                        {document.page_count
                          ? ` · ${document.page_count} pages`
                          : ""}{" "}
                        · hash {document.content_hash.slice(0, 12)}
                      </p>
                    </div>
                    <Button
                      variant="secondary"
                      onClick={() => void openPreview(document.id)}
                    >
                      Preview text
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>

        <Card>
          <CardHeader
            title="Agent pipeline"
            action={
              <div className="flex gap-2">
                <Button
                  onClick={() => void onRunPipeline(false)}
                  disabled={running || documents.length === 0}
                >
                  {running ? "Running…" : "Run pipeline"}
                </Button>
                {latestRun ? (
                  <Button
                    variant="secondary"
                    onClick={() => void onRunPipeline(true)}
                    disabled={running}
                    title="Force a fresh run over the same document"
                  >
                    Re-run
                  </Button>
                ) : null}
              </div>
            }
          />
          <div className="px-5 py-4">
            {!latestRun ? (
              <EmptyState
                title="No run yet"
                description="Upload a summary, then run the pipeline to extract instructions."
              />
            ) : (
              <PipelinePanel run={latestRun} />
            )}
          </div>
        </Card>
      </div>

      {instructions.length > 0 ? (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <StatTile label="Extracted" value={instructions.length} />
            <StatTile label="Auto-validated" value={safe.length} tone="green" />
            <StatTile label="Needs review" value={flagged.length} tone="amber" />
            <StatTile label="Active tasks" value={activeTasks.length} tone="teal" />
          </div>

          <Card>
            <CardHeader
              title="Extracted instructions"
              subtitle="Each row links back to the exact wording it came from."
              action={
                flagged.length > 0 ? (
                  <Link
                    href={`/hospital/reviews?case=${caseId}`}
                    className="text-sm font-medium text-amber-800 hover:underline"
                  >
                    {flagged.length} awaiting review →
                  </Link>
                ) : null
              }
            />
            <div className="px-5 py-4">
              <ul className="space-y-2.5">
                {instructions.map((instruction) => (
                  <InstructionRow
                    key={instruction.id}
                    instruction={instruction}
                    onInspect={() => setEvidenceFor(instruction.id)}
                  />
                ))}
              </ul>
            </div>
          </Card>
        </>
      ) : null}

      {tasks.length > 0 ? (
        <Card>
          <CardHeader
            title="Follow-up tasks"
            subtitle="Completion is self-reported by the patient and is not clinical verification."
            action={
              <Button
                variant="secondary"
                onClick={() => void refreshTasks()}
                disabled={refreshingTasks}
              >
                {refreshingTasks ? "Refreshing…" : "Refresh status"}
              </Button>
            }
          />
          {taskRefreshError ? (
            <div className="px-5 pt-4">
              <ErrorNotice message={taskRefreshError} />
            </div>
          ) : null}
          <div className="px-5 py-4">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-ink-200 text-xs uppercase tracking-wide text-ink-500">
                    <th scope="col" className="py-2 pr-4 font-medium">Task</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Type</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Due</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Repeats</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Completion</th>
                    <th scope="col" className="py-2 font-medium">Visible to patient</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-100">
                  {tasks.map((task) => (
                    <tr key={task.id}>
                      <td className="py-2.5 pr-4 text-ink-900">{task.title}</td>
                      <td className="py-2.5 pr-4 text-ink-600">
                        {taskTypeLabel(task.task_type)}
                      </td>
                      <td className="py-2.5 pr-4 text-ink-600">
                        {task.due_date ? formatDate(task.due_date) : "—"}
                      </td>
                      <td className="py-2.5 pr-4 text-ink-600">
                        {task.recurrence === "NONE"
                          ? "—"
                          : task.recurrence.replace(/_/g, " ").toLowerCase()}
                      </td>
                      <td className="py-2.5 pr-4">
                        {task.patient_completion_count > 0 ? (
                          <div className="space-y-1">
                            <Badge tone="green">Completed</Badge>
                            <p className="text-xs text-ink-500">
                              {task.patient_completion_count} patient-reported{" "}
                              {task.patient_completion_count === 1
                                ? "completion"
                                : "completions"}
                            </p>
                            {task.latest_patient_completion_date ? (
                              <p className="text-xs text-ink-500">
                                Latest:{" "}
                                {formatDate(task.latest_patient_completion_date)}
                              </p>
                            ) : null}
                          </div>
                        ) : task.is_active ? (
                          <span className="text-xs text-ink-500">
                            Not completed yet
                          </span>
                        ) : (
                          <span className="text-xs text-ink-400">—</span>
                        )}
                      </td>
                      <td className="py-2.5">
                        {task.is_active ? (
                          <Badge tone="green">Visible</Badge>
                        ) : (
                          <Badge tone="amber">Hidden — awaiting review</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </Card>
      ) : null}

      <Modal
        open={preview !== null}
        onClose={() => setPreview(null)}
        title={preview?.original_filename ?? "Document"}
        wide
      >
        <p className="mb-3 text-xs text-ink-500">
          Raw extracted text, exactly as stored. This is what the extraction
          agent reads, and it is treated as untrusted data.
        </p>
        <pre className="max-h-[28rem] overflow-auto whitespace-pre-wrap rounded-lg border border-ink-200 bg-ink-50 p-4 font-mono text-xs leading-relaxed text-ink-800">
          {preview?.extracted_text}
        </pre>
      </Modal>

      <EvidenceInspector
        instructionId={evidenceFor}
        open={evidenceFor !== null}
        onClose={() => setEvidenceFor(null)}
      />
    </div>
  );
}

function PipelinePanel({ run }: { run: AgentRun }) {
  const failed = run.status === "FAILED";

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge
          tone={
            failed
              ? "red"
              : run.status === "COMPLETED_WITH_REVIEW"
                ? "amber"
                : "green"
          }
        >
          {run.status.replace(/_/g, " ").toLowerCase()}
        </Badge>
        <Badge tone="neutral">engine: {run.extraction_engine}</Badge>
        {run.model_name ? (
          <Badge tone="neutral">{run.model_name}</Badge>
        ) : null}
        <span className="text-xs text-ink-500">
          {formatDateTime(run.finished_at ?? run.started_at)}
        </span>
      </div>

      {failed ? (
        <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2.5">
          <p className="text-sm font-medium text-red-900">
            Stopped safely: {run.error_category.replace(/_/g, " ").toLowerCase()}
          </p>
          {run.error_message ? (
            <p className="mt-1 text-xs text-red-800">{run.error_message}</p>
          ) : null}
          <p className="mt-1.5 text-xs text-red-800">
            No instructions, tasks or review items were created by this run.
          </p>
        </div>
      ) : null}

      {run.progress ? (
        <ol className="space-y-1.5">
          {run.progress.stages.map((stage) => (
            <li key={stage.key} className="flex items-center gap-2.5 text-sm">
              <span
                aria-hidden
                className={cn(
                  "flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-xs",
                  stage.state === "done"
                    ? "bg-teal-600 text-white"
                    : stage.state === "failed"
                      ? "bg-red-600 text-white"
                      : "bg-ink-200 text-ink-500",
                )}
              >
                {stage.state === "done" ? "✓" : stage.state === "failed" ? "✕" : "·"}
              </span>
              <span
                className={
                  stage.state === "done" ? "text-ink-800" : "text-ink-400"
                }
              >
                {stage.label}
              </span>
            </li>
          ))}
        </ol>
      ) : null}

      {!failed ? (
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <StatTile label="Extracted" value={run.instructions_extracted} />
          <StatTile label="Safe" value={run.instructions_safe} tone="green" />
          <StatTile label="Flagged" value={run.instructions_flagged} tone="amber" />
          <StatTile label="Tasks" value={run.tasks_created} tone="teal" />
        </div>
      ) : null}
    </div>
  );
}

function InstructionRow({
  instruction,
  onInspect,
}: {
  instruction: Instruction;
  onInspect: () => void;
}) {
  const evidence = instruction.evidence[0];
  const verified =
    evidence?.validation_status === "VERIFIED_EXACT" ||
    evidence?.validation_status === "VERIFIED_NORMALIZED";

  return (
    <li
      className={cn(
        "rounded-lg border px-4 py-3",
        instruction.requires_review
          ? "border-amber-200 bg-amber-50/50"
          : "border-ink-200",
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-ink-900">{instruction.title}</p>
          <p className="mt-0.5 font-mono text-xs text-ink-600">
            {instruction.raw_text}
          </p>

          <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
            <Badge tone="neutral">{instruction.instruction_type}</Badge>
            <Badge
              tone={
                instruction.status === "HUMAN_APPROVED"
                  ? "green"
                  : instruction.status === "VALIDATED_SAFE"
                    ? "teal"
                    : instruction.status === "REJECTED"
                      ? "red"
                      : "amber"
              }
            >
              {instruction.status.replace(/_/g, " ").toLowerCase()}
            </Badge>
            <Badge tone={verified ? "green" : "red"}>
              {verified ? "evidence verified" : "evidence unverified"}
            </Badge>
            {instruction.model_confidence !== null ? (
              <span className="text-ink-500">
                confidence {instruction.model_confidence.toFixed(2)}
              </span>
            ) : null}
            <span className="text-ink-500">
              {instruction.resolved_date
                ? formatDate(instruction.resolved_date)
                : "no date"}
              {" · "}
              {instruction.date_resolution_method.replace(/_/g, " ").toLowerCase()}
            </span>
          </div>

          {instruction.review_reason_codes?.length ? (
            <ul className="mt-2 space-y-0.5">
              {instruction.review_reason_codes.map((code) => (
                <li key={code} className="text-xs text-amber-900">
                  • {reasonLabel(code)}
                </li>
              ))}
            </ul>
          ) : null}

          {instruction.date_resolution_note ? (
            <p className="mt-1.5 text-xs text-ink-500">
              {instruction.date_resolution_note}
            </p>
          ) : null}
        </div>

        <Button variant="ghost" onClick={onInspect}>
          Evidence
        </Button>
      </div>
    </li>
  );
}
