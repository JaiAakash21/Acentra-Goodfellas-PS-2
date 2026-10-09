"use client";

/**
 * Patient dashboard.
 *
 * Everything on this page comes from the API: progress is computed from
 * database rows, the warning banner repeats only approved summary wording, and
 * each item links back to the exact source quote behind it.
 */

import { useCallback, useEffect, useMemo, useState } from "react";

import { AppShell } from "@/components/AppShell";
import { EvidenceInspector } from "@/components/EvidenceInspector";
import { MiniCalendar } from "@/components/MiniCalendar";
import {
  Badge,
  Button,
  Card,
  CardHeader,
  EmptyState,
  ErrorNotice,
  ProgressBar,
  Spinner,
  StatTile,
  cn,
} from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";
import { ApiError, api } from "@/lib/api";
import {
  addDays,
  endOfMonth,
  formatDate,
  formatTime,
  startOfMonth,
  taskTypeLabel,
  toISODate,
} from "@/lib/format";
import { pickText, t } from "@/lib/i18n";
import type {
  CalendarDay,
  Checklist,
  Occurrence,
  PlanOverview,
  Task,
} from "@/types/api";

type Filter = "all" | "pending" | "completed" | "appointment" | "test" | "care";

const FILTERS: Array<{ key: Filter; labelKey: string }> = [
  { key: "all", labelKey: "allItems" },
  { key: "pending", labelKey: "pending" },
  { key: "completed", labelKey: "completed" },
  { key: "appointment", labelKey: "appointments" },
  { key: "test", labelKey: "tests" },
  { key: "care", labelKey: "medicines" },
];

export default function PatientDashboardPage() {
  return (
    <AppShell allow={["PATIENT"]}>
      <PatientDashboard />
    </AppShell>
  );
}

function PatientDashboard() {
  const { language } = useAuth();
  const [plan, setPlan] = useState<PlanOverview | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [checklist, setChecklist] = useState<Checklist | null>(null);
  const [calendarDays, setCalendarDays] = useState<CalendarDay[]>([]);
  const [dayOccurrences, setDayOccurrences] = useState<Occurrence[]>([]);
  const [month, setMonth] = useState(() => startOfMonth(new Date()));
  const [selectedDate, setSelectedDate] = useState(() => toISODate(new Date()));
  const [filter, setFilter] = useState<Filter>("all");
  const [evidenceFor, setEvidenceFor] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [calendarLoading, setCalendarLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const loadCore = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [planData, taskData, checklistData] = await Promise.all([
        api.myPlan(),
        api.myTasks(),
        api.todaysChecklist(),
      ]);
      setPlan(planData);
      setTasks(taskData);
      setChecklist(checklistData);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load your plan.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const loadCalendar = useCallback(async (forMonth: Date) => {
    setCalendarLoading(true);
    try {
      const start = toISODate(startOfMonth(forMonth));
      const end = toISODate(endOfMonth(forMonth));
      setCalendarDays(await api.calendar(start, end));
    } catch {
      setCalendarDays([]);
    } finally {
      setCalendarLoading(false);
    }
  }, []);

  const loadDay = useCallback(async (iso: string) => {
    try {
      setDayOccurrences(await api.occurrencesOn(iso, iso));
    } catch {
      setDayOccurrences([]);
    }
  }, []);

  useEffect(() => {
    void loadCore();
  }, [loadCore]);

  useEffect(() => {
    void loadCalendar(month);
  }, [month, loadCalendar]);

  useEffect(() => {
    void loadDay(selectedDate);
  }, [selectedDate, loadDay]);

  const completeOccurrence = async (occurrence: Occurrence) => {
    const key = `${occurrence.task_id}:${occurrence.occurrence_key}`;
    setBusyKey(key);
    setActionError(null);
    try {
      await api.completeOccurrence(
        occurrence.task_id,
        occurrence.occurrence_key,
      );
      // Re-read from the server rather than guessing the new state locally.
      const [checklistData, planData] = await Promise.all([
        api.todaysChecklist(),
        api.myPlan(),
      ]);
      setChecklist(checklistData);
      setPlan(planData);
      await Promise.all([loadCalendar(month), loadDay(selectedDate)]);
    } catch (err) {
      setActionError(
        err instanceof ApiError
          ? err.message
          : "Could not record that. Please try again.",
      );
    } finally {
      setBusyKey(null);
    }
  };

  const filteredTasks = useMemo(() => {
    return tasks.filter((task) => {
      switch (filter) {
        case "pending":
          return task.status === "PENDING";
        case "completed":
          return task.status === "COMPLETED";
        case "appointment":
          return task.task_type === "APPOINTMENT" || task.task_type === "REFERRAL";
        case "test":
          return task.task_type === "TEST";
        case "care":
          return [
            "MEDICATION",
            "WOUND_CARE",
            "REHABILITATION",
            "DIET",
            "ACTIVITY",
            "GENERAL_CARE",
          ].includes(task.task_type);
        default:
          return true;
      }
    });
  }, [tasks, filter]);

  if (loading) {
    return (
      <div className="py-16">
        <Spinner label={t("loading", language)} />
      </div>
    );
  }

  if (error) {
    return <ErrorNotice message={error} onRetry={() => void loadCore()} />;
  }

  if (!plan) return null;

  return (
    <div className="space-y-5">
      <PatientHeader plan={plan} />

      {plan.warning_signs.length > 0 ? (
        <section
          className="rounded-xl border-2 border-red-300 bg-red-50 p-4"
          aria-labelledby="warning-heading"
        >
          <h2
            id="warning-heading"
            className="flex items-center gap-2 text-sm font-semibold text-red-900"
          >
            <span aria-hidden>⚠</span>
            {t("warningSignsTitle", language)}
          </h2>
          <ul className="mt-2.5 space-y-1.5">
            {plan.warning_signs.map((sign) => (
              <li key={sign.instruction_id} className="text-sm text-red-900">
                • {sign.sign_text}
                {sign.action_text ? (
                  <span className="font-medium"> {sign.action_text}</span>
                ) : null}
              </li>
            ))}
          </ul>
          <p className="mt-2.5 text-xs text-red-800">
            {t("warningSignsNote", language)}
          </p>
        </section>
      ) : null}

      {plan.pending_review_count > 0 ? (
        <section className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3">
          <p className="text-sm font-medium text-amber-900">
            {plan.pending_review_count} {t("pendingReview", language)}
          </p>
          <p className="mt-1 text-xs text-amber-800">
            {t("pendingReviewNote", language)}
          </p>
        </section>
      ) : null}

      {actionError ? <ErrorNotice message={actionError} /> : null}

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-5">
          <Card>
            <CardHeader
              title={t("todaysChecklist", language)}
              subtitle={
                checklist
                  ? `${formatDate(checklist.date)} · ${checklist.completed}/${checklist.total} ${t("completed", language).toLowerCase()}`
                  : undefined
              }
            />
            <div className="px-5 py-4">
              {checklist && checklist.occurrences.length > 0 ? (
                <>
                  <ul className="space-y-2">
                    {checklist.occurrences.map((occurrence) => {
                      const key = `${occurrence.task_id}:${occurrence.occurrence_key}`;
                      const busy = busyKey === key;
                      return (
                        <li
                          key={key}
                          className={cn(
                            "flex items-start gap-3 rounded-lg border px-3.5 py-3 transition",
                            occurrence.is_completed
                              ? "border-emerald-200 bg-emerald-50"
                              : "border-ink-200 bg-white",
                          )}
                        >
                          <input
                            type="checkbox"
                            id={key}
                            checked={occurrence.is_completed}
                            disabled={occurrence.is_completed || busy}
                            onChange={() => void completeOccurrence(occurrence)}
                            className="mt-0.5 h-4 w-4 shrink-0 rounded border-ink-300 text-teal-700 focus:ring-teal-500 disabled:opacity-60"
                          />
                          <label htmlFor={key} className="min-w-0 flex-1 cursor-pointer">
                            <span
                              className={cn(
                                "block text-sm font-medium",
                                occurrence.is_completed
                                  ? "text-emerald-900 line-through"
                                  : "text-ink-900",
                              )}
                            >
                              {pickText(
                                occurrence.patient_friendly_text,
                                language,
                                occurrence.title,
                              )}
                            </span>
                            <span className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-ink-500">
                              <Badge tone="neutral">
                                {taskTypeLabel(occurrence.task_type)}
                              </Badge>
                              {occurrence.scheduled_time ? (
                                <span>{formatTime(occurrence.scheduled_time)}</span>
                              ) : null}
                              {busy ? <span>Saving…</span> : null}
                            </span>
                          </label>
                          {occurrence.instruction_id ? (
                            <button
                              type="button"
                              onClick={() =>
                                setEvidenceFor(occurrence.instruction_id)
                              }
                              className="shrink-0 text-xs font-medium text-teal-800 hover:underline"
                            >
                              {t("viewEvidence", language)}
                            </button>
                          ) : null}
                        </li>
                      );
                    })}
                  </ul>
                  <p className="mt-3 text-xs text-ink-500">
                    {t("selfReportNote", language)}
                  </p>
                </>
              ) : (
                <EmptyState title={t("noTasksToday", language)} />
              )}
            </div>
          </Card>

          <Card>
            <CardHeader
              title={t("myPlan", language)}
              subtitle={`${tasks.length} active item${tasks.length === 1 ? "" : "s"}`}
            />
            <div className="border-b border-ink-200 px-5 py-3">
              <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter">
                {FILTERS.map((entry) => (
                  <button
                    key={entry.key}
                    type="button"
                    onClick={() => setFilter(entry.key)}
                    aria-pressed={filter === entry.key}
                    className={cn(
                      "rounded-full px-3 py-1 text-xs font-medium transition",
                      filter === entry.key
                        ? "bg-teal-700 text-white"
                        : "bg-ink-100 text-ink-700 hover:bg-ink-200",
                    )}
                  >
                    {t(entry.labelKey, language)}
                  </button>
                ))}
              </div>
            </div>

            <div className="px-5 py-4">
              {filteredTasks.length === 0 ? (
                <EmptyState title={t("noTasks", language)} />
              ) : (
                <ul className="space-y-2.5">
                  {filteredTasks.map((task) => (
                    <TaskCard
                      key={task.id}
                      task={task}
                      language={language}
                      onInspect={() => setEvidenceFor(task.instruction_id)}
                    />
                  ))}
                </ul>
              )}
            </div>
          </Card>
        </div>

        <aside className="space-y-5">
          <Card>
            <CardHeader title={t("progress", language)} />
            <div className="space-y-4 px-5 py-4">
              <ProgressBar
                percent={plan.progress.percent}
                label="Last 30 days"
              />
              <div className="grid grid-cols-2 gap-2">
                <StatTile label="Active items" value={plan.progress.total_tasks} />
                <StatTile
                  label="Done (30d)"
                  value={plan.progress.window_completed_occurrences}
                  tone="green"
                />
              </div>
              <p className="text-xs text-ink-500">
                Calculated from your recorded completions, not from this screen.
              </p>
            </div>
          </Card>

          <Card>
            <CardHeader title={t("calendar", language)} />
            <div className="px-4 py-4">
              <MiniCalendar
                month={month}
                days={calendarDays}
                selectedDate={selectedDate}
                onSelectDate={setSelectedDate}
                onChangeMonth={setMonth}
                loading={calendarLoading}
              />

              <div className="mt-4 border-t border-ink-200 pt-3">
                <p className="text-xs font-semibold uppercase tracking-wide text-ink-500">
                  {formatDate(selectedDate)}
                </p>
                {dayOccurrences.length === 0 ? (
                  <p className="mt-2 text-sm text-ink-500">
                    {t("noTasks", language)}
                  </p>
                ) : (
                  <ul className="mt-2 space-y-1.5">
                    {dayOccurrences.map((occurrence) => (
                      <li
                        key={`${occurrence.task_id}:${occurrence.occurrence_key}`}
                        className="flex items-start gap-2 text-sm"
                      >
                        <span
                          aria-hidden
                          className={cn(
                            "mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full",
                            occurrence.is_completed
                              ? "bg-emerald-500"
                              : "bg-amber-500",
                          )}
                        />
                        <span className="min-w-0 text-ink-700">
                          {pickText(
                            occurrence.patient_friendly_text,
                            language,
                            occurrence.title,
                          )}
                          {occurrence.scheduled_time ? (
                            <span className="text-ink-400">
                              {" "}
                              · {formatTime(occurrence.scheduled_time)}
                            </span>
                          ) : null}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </Card>
        </aside>
      </div>

      <EvidenceInspector
        instructionId={evidenceFor}
        open={evidenceFor !== null}
        onClose={() => setEvidenceFor(null)}
      />
    </div>
  );
}

function PatientHeader({ plan }: { plan: PlanOverview }) {
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-start justify-between gap-4 px-5 py-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg font-semibold text-ink-900">
              {plan.patient.full_name}
            </h1>
            <Badge tone="violet">Synthetic</Badge>
          </div>
          <dl className="mt-2 flex flex-wrap gap-x-6 gap-y-1 text-sm">
            <div className="flex gap-1.5">
              <dt className="text-ink-500">Patient ID</dt>
              <dd className="font-mono text-ink-800">
                {plan.patient.synthetic_mrn}
              </dd>
            </div>
            {plan.primary_diagnosis_text ? (
              <div className="flex gap-1.5">
                <dt className="text-ink-500">Diagnosis</dt>
                <dd className="text-ink-800">{plan.primary_diagnosis_text}</dd>
              </div>
            ) : null}
            <div className="flex gap-1.5">
              <dt className="text-ink-500">Discharged</dt>
              <dd className="text-ink-800">{formatDate(plan.discharge_date)}</dd>
            </div>
            {plan.hospital_name ? (
              <div className="flex gap-1.5">
                <dt className="text-ink-500">Hospital</dt>
                <dd className="text-ink-800">{plan.hospital_name}</dd>
              </div>
            ) : null}
          </dl>
        </div>
      </div>
      <p className="border-t border-ink-200 bg-ink-50 px-5 py-2.5 text-xs text-ink-600">
        {plan.disclaimer}
      </p>
    </Card>
  );
}

function TaskCard({
  task,
  language,
  onInspect,
}: {
  task: Task;
  language: "en" | "ta" | "hi";
  onInspect: () => void;
}) {
  const friendly = pickText(task.patient_friendly_text, language, task.title);
  const isCompleted = task.status === "COMPLETED";

  return (
    <li
      className={cn(
        "rounded-lg border px-4 py-3",
        isCompleted ? "border-emerald-200 bg-emerald-50" : "border-ink-200",
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p
            className={cn(
              "text-sm font-medium",
              isCompleted ? "text-emerald-900" : "text-ink-900",
            )}
          >
            {friendly}
          </p>

          {friendly !== task.description ? (
            <details className="mt-1.5">
              <summary className="cursor-pointer text-xs text-ink-500 hover:text-ink-700">
                {t("originalWording", language)}
              </summary>
              <p className="mt-1 rounded border border-ink-200 bg-ink-50 px-2.5 py-1.5 font-mono text-xs text-ink-700">
                {task.description}
              </p>
            </details>
          ) : null}

          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
            <Badge tone="neutral">{taskTypeLabel(task.task_type)}</Badge>
            {task.due_date ? (
              <span className="text-ink-600">
                {t("dueOn", language)} {formatDate(task.due_date)}
              </span>
            ) : (
              <span className="text-ink-400">{t("noDateYet", language)}</span>
            )}
            {task.recurrence !== "NONE" ? (
              <Badge tone="teal">
                {task.recurrence.replace(/_/g, " ").toLowerCase()}
              </Badge>
            ) : null}
            {isCompleted ? <Badge tone="green">{t("done", language)}</Badge> : null}
          </div>
        </div>

        {task.instruction_id ? (
          <Button variant="ghost" onClick={onInspect}>
            {t("viewEvidence", language)}
          </Button>
        ) : null}
      </div>
    </li>
  );
}
