/**
 * Typed API client.
 *
 * Auth uses the HttpOnly cookies the backend sets at login, plus the readable
 * CSRF token echoed in a header on every state-changing request. The access
 * token is never written to localStorage: a token in storage is readable by
 * any script on the page, and these are clinical records.
 */

import type {
  AdminUser,
  AgentRun,
  AskResponse,
  AuditEntry,
  CalendarDay,
  CaseTask,
  CaseDocument,
  CaseDocumentDetail,
  CaseMetrics,
  CaseSummary,
  ChatSession,
  Checklist,
  CurrentUser,
  EvidenceDetail,
  Instruction,
  LoginResponse,
  NotificationRecord,
  Occurrence,
  Page,
  PatientProfile,
  PlanOverview,
  Progress,
  ProviderMatchResponse,
  ProviderRecord,
  Review,
  ReviewStatus,
  SystemHealth,
  Task,
  TimelineEntry,
} from "@/types/api";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

const CSRF_COOKIE = "carebridge_csrf";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;
  readonly correlationId: string;

  constructor(
    status: number,
    code: string,
    message: string,
    details: Record<string, unknown> = {},
    correlationId = "",
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.correlationId = correlationId;
  }

  get isAuthError(): boolean {
    return this.status === 401;
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=").slice(1).join("=")) : null;
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  formData?: FormData;
  signal?: AbortSignal;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  const headers: Record<string, string> = {};

  if (method !== "GET" && method !== "HEAD") {
    const csrf = readCookie(CSRF_COOKIE);
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }

  let body: BodyInit | undefined;
  if (options.formData) {
    body = options.formData;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body,
      credentials: "include",
      signal: options.signal,
      cache: "no-store",
    });
  } catch (error) {
    if ((error as Error).name === "AbortError") throw error;
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      "Could not reach the CareBridge API. Check that the backend is running.",
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    const errorBody = payload as { error?: Record<string, unknown> } | null;
    const detail = errorBody?.error;
    throw new ApiError(
      response.status,
      (detail?.code as string) ?? "HTTP_ERROR",
      (detail?.message as string) ?? `Request failed (${response.status}).`,
      (detail?.details as Record<string, unknown>) ?? {},
      (detail?.correlation_id as string) ?? "",
    );
  }

  return payload as T;
}

function query(params: Record<string, string | number | boolean | undefined | null>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  // --- Auth ---------------------------------------------------------------
  login: (email: string, password: string) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: { email, password },
    }),

  logout: () => request<{ message: string }>("/auth/logout", { method: "POST" }),

  me: (signal?: AbortSignal) => request<CurrentUser>("/auth/me", { signal }),

  refresh: () => request<{ access_token: string }>("/auth/refresh", { method: "POST" }),

  changePassword: (currentPassword: string, newPassword: string) =>
    request<{ message: string }>("/auth/change-password", {
      method: "POST",
      body: { current_password: currentPassword, new_password: newPassword },
    }),

  // --- Patient ------------------------------------------------------------
  myProfile: () => request<PatientProfile>("/patients/me"),
  myPlan: (signal?: AbortSignal) => request<PlanOverview>("/patients/me/plan", { signal }),
  myTasks: (signal?: AbortSignal) => request<Task[]>("/tasks", { signal }),
  myTimeline: (signal?: AbortSignal) => request<TimelineEntry[]>("/tasks/timeline", { signal }),
  myProgress: () => request<Progress>("/tasks/progress"),
  todaysChecklist: (signal?: AbortSignal) =>
    request<Checklist>("/tasks/today", { signal }),

  completeOccurrence: (taskId: number, occurrenceKey: string, note?: string) =>
    request<{ task: Task; completion: unknown; progress: Progress; notice: string }>(
      `/tasks/${taskId}/occurrences/${encodeURIComponent(occurrenceKey)}/complete`,
      { method: "POST", body: { note: note ?? null } },
    ),

  calendar: (startDate: string, endDate: string, signal?: AbortSignal) =>
    request<CalendarDay[]>(
      `/calendar${query({ start_date: startDate, end_date: endDate })}`,
      { signal },
    ),

  occurrencesOn: (startDate: string, endDate?: string, signal?: AbortSignal) =>
    request<Occurrence[]>(
      `/calendar/occurrences${query({ start_date: startDate, end_date: endDate })}`,
      { signal },
    ),

  // --- Evidence -----------------------------------------------------------
  evidence: (evidenceId: number) =>
    request<EvidenceDetail>(`/evidence/${evidenceId}`),
  evidenceForInstruction: (instructionId: number) =>
    request<EvidenceDetail[]>(`/evidence/instructions/${instructionId}`),

  // --- Assistant ----------------------------------------------------------
  startChat: (language?: string) =>
    request<ChatSession>("/chat/sessions", {
      method: "POST",
      body: { language: language ?? null },
    }),
  getChat: (sessionUid: string) =>
    request<ChatSession>(`/chat/sessions/${sessionUid}`),
  ask: (sessionUid: string, message: string, language?: string) =>
    request<AskResponse>(`/chat/sessions/${sessionUid}/messages`, {
      method: "POST",
      body: { message, language: language ?? null },
    }),

  // --- Notifications ------------------------------------------------------
  notifications: (unreadOnly = false) =>
    request<NotificationRecord[]>(`/notifications${query({ unread_only: unreadOnly })}`),
  markNotificationRead: (id: number) =>
    request<NotificationRecord>(`/notifications/${id}/read`, { method: "POST" }),

  // --- Hospital authority -------------------------------------------------
  caseMetrics: (signal?: AbortSignal) =>
    request<CaseMetrics>("/cases/metrics", { signal }),

  listCases: (
    params: { status?: string; search?: string; limit?: number; offset?: number } = {},
    signal?: AbortSignal,
  ) => request<Page<CaseSummary>>(`/cases${query(params)}`, { signal }),

  getCase: (caseId: number, signal?: AbortSignal) =>
    request<CaseSummary>(`/cases/${caseId}`, { signal }),

  createCase: (body: {
    patient_id: number;
    hospital_id: number;
    primary_diagnosis_text?: string;
    department?: string;
  }) => request<CaseSummary>("/cases", { method: "POST", body }),

  listPatients: (search?: string) =>
    request<PatientProfile[]>(`/patients${query({ search })}`),

  createPatient: (body: {
    hospital_id: number;
    full_name: string;
    synthetic_mrn?: string;
    date_of_birth?: string;
    sex?: string;
    phone?: string;
    preferred_language?: string;
    city?: string;
    notes?: string;
    login_email?: string;
    login_password?: string;
  }) =>
    request<{
      patient: PatientProfile;
      login_email: string | null;
      notice: string;
    }>("/patients", { method: "POST", body }),

  listDocuments: (caseId: number) =>
    request<CaseDocument[]>(`/cases/${caseId}/documents`),

  getDocument: (caseId: number, documentId: number) =>
    request<CaseDocumentDetail>(`/cases/${caseId}/documents/${documentId}`),

  uploadDocument: (caseId: number, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<CaseDocument>(`/cases/${caseId}/documents`, {
      method: "POST",
      formData,
    });
  },

  startPipeline: (caseId: number, documentId?: number, force = false) =>
    request<AgentRun>(`/cases/${caseId}/pipeline-runs`, {
      method: "POST",
      body: { document_id: documentId ?? null, force },
    }),

  listRuns: (caseId: number) => request<AgentRun[]>(`/cases/${caseId}/runs`),
  getRun: (runId: number) => request<AgentRun>(`/agent-runs/${runId}`),

  caseInstructions: (caseId: number) =>
    request<Instruction[]>(`/cases/${caseId}/instructions`),

  caseTasks: (caseId: number) => request<CaseTask[]>(`/cases/${caseId}/tasks`),

  // --- Reviews ------------------------------------------------------------
  listReviews: (
    params: { status?: ReviewStatus; case_id?: number; limit?: number; offset?: number } = {},
    signal?: AbortSignal,
  ) => request<Page<Review>>(`/reviews${query(params)}`, { signal }),

  getReview: (reviewId: number) => request<Review>(`/reviews/${reviewId}`),

  approveReview: (
    reviewId: number,
    body: {
      notes?: string;
      assigned_date?: string;
      assigned_time?: string;
      assigned_date_reason?: string;
    } = {},
  ) => request<Review>(`/reviews/${reviewId}/approve`, { method: "POST", body }),

  editApproveReview: (
    reviewId: number,
    body: {
      edits: Record<string, string | null>;
      notes?: string;
      assigned_date?: string;
      assigned_date_reason?: string;
    },
  ) => request<Review>(`/reviews/${reviewId}/edit-approve`, { method: "POST", body }),

  rejectReview: (reviewId: number, notes: string) =>
    request<Review>(`/reviews/${reviewId}/reject`, { method: "POST", body: { notes } }),

  requestClarification: (reviewId: number, clarificationRequest: string, notes?: string) =>
    request<Review>(`/reviews/${reviewId}/request-clarification`, {
      method: "POST",
      body: { clarification_request: clarificationRequest, notes: notes ?? null },
    }),

  // --- Providers ----------------------------------------------------------
  listProviders: (params: { specialty?: string; city?: string } = {}) =>
    request<ProviderRecord[]>(`/providers${query(params)}`),

  matchProviders: (params: {
    service_text?: string;
    service_code?: string;
    specialty?: string;
    city?: string;
    language?: string;
    limit?: number;
  }) => request<ProviderMatchResponse>(`/providers/match${query(params)}`),

  // --- Admin --------------------------------------------------------------
  adminUsers: (params: { role?: string; limit?: number; offset?: number } = {}) =>
    request<Page<AdminUser>>(`/admin/users${query(params)}`),

  createUser: (body: {
    email: string;
    full_name: string;
    password: string;
    role: string;
    hospital_ids: number[];
  }) => request<AdminUser>("/admin/users", { method: "POST", body }),

  updateUser: (
    userId: number,
    body: Partial<{
      full_name: string;
      role: string;
      is_active: boolean;
      hospital_ids: number[];
    }>,
  ) => request<AdminUser>(`/admin/users/${userId}`, { method: "PATCH", body }),

  hospitals: () =>
    request<
      Array<{
        id: number;
        name: string;
        code: string;
        city: string | null;
        is_synthetic: boolean;
        is_active: boolean;
      }>
    >("/admin/hospitals"),

  facilities: () =>
    request<
      Array<{
        id: number;
        name: string;
        code: string;
        facility_type: string;
        city: string;
        address_line: string | null;
        phone: string | null;
        is_active: boolean;
        is_synthetic: boolean;
      }>
    >("/admin/facilities"),

  createProvider: (body: {
    display_name: string;
    code: string;
    provider_type: string;
    specialty?: string;
    facility_id?: number;
    phone?: string;
    is_active: boolean;
  }) => request<{ id: number; display_name: string; code: string }>("/admin/providers", {
    method: "POST",
    body,
  }),

  addProviderService: (
    providerId: number,
    body: {
      service_code: string;
      service_name: string;
      service_category: string;
      is_active: boolean;
    },
  ) =>
    request<{ id: number; service_code: string }>(
      `/admin/providers/${providerId}/services`,
      { method: "POST", body },
    ),

  addProviderLanguage: (providerId: number, language: string) =>
    request<{ id: number; language: string }>(
      `/admin/providers/${providerId}/languages`,
      { method: "POST", body: { language } },
    ),

  auditLogs: (
    params: { action?: string; patient_id?: number; limit?: number; offset?: number } = {},
  ) => request<Page<AuditEntry>>(`/admin/audit-logs${query(params)}`),

  systemHealth: () => request<SystemHealth>("/admin/system-health"),
};
