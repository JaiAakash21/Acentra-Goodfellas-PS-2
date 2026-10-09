/** Small presentation helpers. */

export function formatDate(value: string | null | undefined, fallback = "—"): string {
  if (!value) return fallback;
  const parsed = new Date(`${value}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return fallback;
  return parsed.toLocaleDateString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(value: string | null | undefined, fallback = "—"): string {
  if (!value) return fallback;
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return fallback;
  return parsed.toLocaleString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatTime(value: string | null | undefined): string {
  if (!value) return "";
  const [hour, minute] = value.split(":");
  if (hour === undefined || minute === undefined) return "";
  const h = Number(hour);
  const suffix = h >= 12 ? "pm" : "am";
  const display = h % 12 === 0 ? 12 : h % 12;
  return `${display}:${minute} ${suffix}`;
}

export function toISODate(date: Date): string {
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function addDays(date: Date, days: number): Date {
  const next = new Date(date);
  next.setDate(next.getDate() + days);
  return next;
}

export function startOfMonth(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), 1);
}

export function endOfMonth(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth() + 1, 0);
}

const TASK_TYPE_LABELS: Record<string, string> = {
  MEDICATION: "Medication",
  APPOINTMENT: "Appointment",
  TEST: "Test",
  REFERRAL: "Referral",
  WOUND_CARE: "Wound care",
  REHABILITATION: "Rehabilitation",
  DIET: "Diet",
  ACTIVITY: "Activity",
  GENERAL_CARE: "General care",
  WARNING_SIGN: "Warning sign",
};

export function taskTypeLabel(value: string): string {
  return TASK_TYPE_LABELS[value] ?? titleCase(value);
}

export function titleCase(value: string): string {
  return value
    .toLowerCase()
    .split(/[_\s]+/)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

const REASON_LABELS: Record<string, string> = {
  MISSING_DOSE: "No dose stated",
  MISSING_FREQUENCY: "No frequency stated",
  MISSING_DURATION: "No duration stated",
  MISSING_DATE: "No date could be resolved",
  AMBIGUOUS_DATE: "Date wording is ambiguous",
  AMBIGUOUS_WORDING: "Open-ended wording",
  CONFLICTING_INSTRUCTION: "Conflicting instructions",
  EVIDENCE_NOT_VERIFIED: "Quote not found in document",
  EVIDENCE_MISSING: "Evidence could not be checked",
  LOW_CONFIDENCE: "Low extraction confidence",
  UNSUPPORTED_INTERPRETATION: "Reads as interpretation, not transcription",
  CLINICALLY_SENSITIVE: "Clinically sensitive",
  MISSING_TEST_NAME: "Test not clearly named",
  MISSING_SPECIALTY: "Referral specialty missing",
  PATIENT_QUESTION: "Patient question",
  STRUCTURAL_HEADING: "Document heading, not an instruction",
  SUSPICIOUS_CONTENT: "Suspicious document content",
};

export function reasonLabel(code: string): string {
  return REASON_LABELS[code] ?? titleCase(code);
}

export function fileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
