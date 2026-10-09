"use client";

/** Month calendar. Days with plan items are highlighted from the database. */

import { useMemo } from "react";

import { cn } from "@/components/ui";
import { endOfMonth, startOfMonth, toISODate } from "@/lib/format";
import type { CalendarDay } from "@/types/api";

const WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"];

export function MiniCalendar({
  month,
  days,
  selectedDate,
  onSelectDate,
  onChangeMonth,
  loading,
}: {
  month: Date;
  days: CalendarDay[];
  selectedDate: string;
  onSelectDate: (iso: string) => void;
  onChangeMonth: (next: Date) => void;
  loading?: boolean;
}) {
  const byDate = useMemo(() => {
    const map = new Map<string, CalendarDay>();
    for (const day of days) map.set(day.date, day);
    return map;
  }, [days]);

  const cells = useMemo(() => {
    const first = startOfMonth(month);
    const last = endOfMonth(month);
    // Monday-first grid.
    const leading = (first.getDay() + 6) % 7;
    const out: Array<Date | null> = Array.from({ length: leading }, () => null);
    for (let day = 1; day <= last.getDate(); day += 1) {
      out.push(new Date(month.getFullYear(), month.getMonth(), day));
    }
    while (out.length % 7 !== 0) out.push(null);
    return out;
  }, [month]);

  const todayIso = toISODate(new Date());
  const monthLabel = month.toLocaleDateString(undefined, {
    month: "long",
    year: "numeric",
  });

  return (
    <div>
      <div className="mb-3 flex items-center justify-between">
        <button
          type="button"
          onClick={() =>
            onChangeMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))
          }
          className="rounded-md px-2 py-1 text-sm text-ink-600 hover:bg-ink-100"
          aria-label="Previous month"
        >
          ‹
        </button>
        <p className="text-sm font-semibold text-ink-900" aria-live="polite">
          {monthLabel}
        </p>
        <button
          type="button"
          onClick={() =>
            onChangeMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))
          }
          className="rounded-md px-2 py-1 text-sm text-ink-600 hover:bg-ink-100"
          aria-label="Next month"
        >
          ›
        </button>
      </div>

      <div
        className="grid grid-cols-7 gap-1 text-center"
        role="grid"
        aria-label={`Calendar for ${monthLabel}`}
      >
        {WEEKDAYS.map((label, index) => (
          <div
            key={`${label}-${index}`}
            className="pb-1 text-xs font-medium text-ink-400"
            aria-hidden
          >
            {label}
          </div>
        ))}

        {cells.map((date, index) => {
          if (!date) {
            return <div key={`empty-${index}`} aria-hidden />;
          }
          const iso = toISODate(date);
          const entry = byDate.get(iso);
          const isSelected = iso === selectedDate;
          const isToday = iso === todayIso;
          const allDone =
            entry !== undefined && entry.total > 0 && entry.pending === 0;

          return (
            <button
              key={iso}
              type="button"
              onClick={() => onSelectDate(iso)}
              aria-current={isToday ? "date" : undefined}
              aria-label={
                entry
                  ? `${iso}: ${entry.total} item${entry.total === 1 ? "" : "s"}, ${entry.pending} pending`
                  : `${iso}: nothing scheduled`
              }
              className={cn(
                "relative flex aspect-square flex-col items-center justify-center rounded-lg text-sm transition",
                isSelected
                  ? "bg-teal-700 font-semibold text-white"
                  : isToday
                    ? "bg-teal-50 font-semibold text-teal-900 ring-1 ring-teal-300"
                    : "text-ink-700 hover:bg-ink-100",
              )}
            >
              {date.getDate()}
              {entry && entry.total > 0 ? (
                <span
                  aria-hidden
                  className={cn(
                    "absolute bottom-1 h-1.5 w-1.5 rounded-full",
                    isSelected
                      ? "bg-white"
                      : allDone
                        ? "bg-emerald-500"
                        : "bg-amber-500",
                  )}
                />
              ) : null}
            </button>
          );
        })}
      </div>

      <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-500">
        <span className="flex items-center gap-1">
          <span aria-hidden className="h-1.5 w-1.5 rounded-full bg-amber-500" />
          Items pending
        </span>
        <span className="flex items-center gap-1">
          <span aria-hidden className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          All done
        </span>
        {loading ? <span className="text-ink-400">Updating…</span> : null}
      </p>
    </div>
  );
}
