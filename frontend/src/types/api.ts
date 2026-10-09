/** Types mirroring the CareBridge API responses. */

export type Role = "PATIENT" | "HOSPITAL_AUTHORITY" | "ADMIN";
export type LanguageCode = "en" | "ta" | "hi";

export interface HospitalSummary {
  id: number;
  name: string;
  code: string;
  city: string | null;
}

export interface CurrentUser {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  preferred_language: string;
  timezone: string;
  patient_id: number | null;
  synthetic_mrn: string | null;
  hospitals: HospitalSummary[];
  last_login_at: string | null;
  is_demo_account: boolean;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_at: string;
  csrf_token: string;
  user: CurrentUser;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
    correlation_id: string;
  };
}

export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface Evidence {
  id: number;
  instruction_id: number;
  document_id: number;
  quote: string;
  page_number: number | null;
  section_label: string | null;
  char_start: number | null;
  char_end: number | null;
  validation_status:
    | "VERIFIED_EXACT"
    | "VERIFIED_NORMALIZED"
    | "NOT_FOUND"
    | "NOT_CHECKED";
  validation_note: string | null;
}

export interface EvidenceDetail extends Evidence {
  instruction_title: string;
  instruction_type: string;
  document_filename: string;
  context_before: string | null;
  context_after: string | null;
  verification_explanation: string;
}

export interface Instruction {
  id: number;
  case_id: number;
  instruction_type: string;
  status:
    | "EXTRACTED"
    | "VALIDATED_SAFE"
    | "NEEDS_REVIEW"
    | "HUMAN_APPROVED"
    | "REJECTED";
  title: string;
  raw_text: string;
  model_confidence: number | null;
  payload: Record<string, unknown>;
  resolved_date: string | null;
  resolved_time: string | null;
  original_date_text: string | null;
  date_resolution_method: string;
  date_resolution_note: string | null;
  requires_review: boolean;
  review_reason: string | null;
  review_reason_codes: string[] | null;
  simplified_text: Record<string, string> | null;
  section_label: string | null;
  page_number: number | null;
  evidence: Evidence[];
}

export type TaskStatus = "PENDING" | "COMPLETED" | "NEEDS_REVIEW" | "CANCELLED";

export interface Task {
  id: number;
  case_id: number;
  patient_id: number;
  instruction_id: number | null;
  task_type: string;
  title: string;
  description: string;
  patient_friendly_text: Record<string, string> | null;
  due_date: string | null;
  due_time: string | null;
  timezone: string;
  recurrence: string;
  recurrence_start_date: string | null;
  recurrence_end_date: string | null;
  occurrence_slots: string[] | null;
  priority: string;
  status: TaskStatus;
  requires_review: boolean;
  is_active: boolean;
  activated_at: string | null;
  created_by_agent: string | null;
}

export interface CaseTask extends Task {
  patient_completion_count: number;
  latest_patient_completion_at: string | null;
  latest_patient_completion_date: string | null;
}

export interface Occurrence {
  task_id: number;
  occurrence_key: string;
  occurrence_date: string;
  slot_index: number;
  scheduled_time: string | null;
  is_completed: boolean;
  completed_at: string | null;
  title: string;
  task_type: string;
  priority: string;
  patient_friendly_text: Record<string, string> | null;
  description: string;
  instruction_id: number | null;
}

export interface Checklist {
  date: string;
  timezone: string;
  total: number;
  completed: number;
  occurrences: Occurrence[];
  note: string;
}

export interface CalendarDay {
  date: string;
  total: number;
  completed: number;
  pending: number;
  types: string[];
}

export interface TimelineEntry {
  task_id: number;
  title: string;
  task_type: string;
  date: string | null;
  recurrence: string;
  recurrence_end_date: string | null;
  status: TaskStatus;
  priority: string;
  has_date: boolean;
  patient_friendly_text: Record<string, string> | null;
  instruction_id: number | null;
}

export interface Progress {
  total_tasks: number;
  completed_tasks: number;
  percent: number;
  window_total_occurrences: number;
  window_completed_occurrences: number;
}

export interface WarningBanner {
  instruction_id: number;
  sign_text: string;
  action_text: string | null;
  severity_label: string | null;
}

export interface PatientProfile {
  id: number;
  hospital_id: number;
  synthetic_mrn: string;
  full_name: string;
  date_of_birth: string | null;
  sex: string | null;
  preferred_language: string;
  timezone: string;
  city: string | null;
  is_synthetic: boolean;
}

export interface PlanOverview {
  patient: PatientProfile;
  case_id: number | null;
  case_reference: string | null;
  case_status: string | null;
  primary_diagnosis_text: string | null;
  discharge_date: string | null;
  hospital_name: string | null;
  progress: Progress;
  warning_signs: WarningBanner[];
  pending_review_count: number;
  notice: string;
  disclaimer: string;
}

export interface CaseSummary {
  id: number;
  case_reference: string;
  patient_id: number;
  hospital_id: number;
  status: string;
  primary_diagnosis_text: string | null;
  admission_date: string | null;
  discharge_date: string | null;
  discharge_date_source: string | null;
  attending_clinician_text: string | null;
  department: string | null;
  plan_published_at: string | null;
  is_synthetic: boolean;
  created_at: string | null;
  patient: {
    id: number;
    full_name: string;
    synthetic_mrn: string;
    preferred_language: string;
    timezone: string;
    city: string | null;
  } | null;
  hospital_name: string | null;
}

export interface CaseDocument {
  id: number;
  case_id: number;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  content_hash: string;
  page_count: number | null;
  text_extraction_method: string;
  created_at: string | null;
}

export interface CaseDocumentDetail extends CaseDocument {
  extracted_text: string;
  section_map: Array<Record<string, unknown>> | null;
}

export interface AgentRun {
  id: number;
  run_uid: string;
  case_id: number;
  document_id: number | null;
  status:
    | "PENDING"
    | "RUNNING"
    | "COMPLETED"
    | "COMPLETED_WITH_REVIEW"
    | "FAILED";
  stage: string;
  error_category: string;
  error_message: string | null;
  extraction_engine: string;
  model_name: string | null;
  attempt_count: number;
  instructions_extracted: number;
  instructions_safe: number;
  instructions_flagged: number;
  tasks_created: number;
  started_at: string | null;
  finished_at: string | null;
  stage_history: Array<{ stage: string; at: string }> | null;
  progress: {
    stages: Array<{ key: string; label: string; state: string }>;
    percent: number;
  } | null;
}

export type ReviewStatus =
  | "OPEN"
  | "APPROVED"
  | "EDIT_APPROVED"
  | "REJECTED"
  | "CLARIFICATION_REQUESTED";

export interface Review {
  id: number;
  case_id: number | null;
  hospital_id: number;
  patient_id: number | null;
  instruction_id: number | null;
  agent_run_id: number | null;
  source: string;
  status: ReviewStatus;
  review_reason: string;
  reason_codes: string[];
  triggered_rule: string | null;
  source_evidence_quote: string | null;
  extracted_value: Record<string, unknown> | null;
  reviewer_user_id: number | null;
  decided_at: string | null;
  decision_notes: string | null;
  reviewer_edits: Record<string, unknown> | null;
  assigned_date: string | null;
  assigned_date_reason: string | null;
  clarification_request: string | null;
  created_at: string;
  instruction: Instruction | null;
}

export interface CaseMetrics {
  total_cases: number;
  needs_review: number;
  plan_active: number;
  processing: number;
  failed: number;
  open_reviews: number;
  active_tasks: number;
  patients: number;
}

export interface ProviderMatchCandidate {
  provider_id: number;
  provider_name: string;
  provider_type: string;
  specialty: string | null;
  facility_name: string | null;
  facility_city: string | null;
  facility_address: string | null;
  phone: string | null;
  languages: string[];
  matched_service_code: string | null;
  matched_service_name: string | null;
  score: number;
  match_reasons: string[];
  is_synthetic: boolean;
}

export interface ProviderMatchResponse {
  query_terms: string[];
  service_codes: string[];
  candidates: ProviderMatchCandidate[];
  disclaimer: string;
  note: string | null;
}

export interface ProviderRecord {
  id: number;
  display_name: string;
  code: string;
  provider_type: string;
  specialty: string | null;
  qualification_text: string | null;
  phone: string | null;
  is_synthetic: boolean;
  is_active: boolean;
  facility_name: string | null;
  facility_city: string | null;
  services: string[];
  languages: string[];
}

export interface ChatMessage {
  id: number;
  role: "USER" | "ASSISTANT";
  content: string;
  language: string | null;
  response_category: string | null;
  cited_record_ids: Array<Record<string, unknown>> | null;
  escalation_review_id: number | null;
  created_at: string;
}

export interface ChatSession {
  session_uid: string;
  language: string;
  case_id: number | null;
  messages: ChatMessage[];
  scope_note: string;
}

export interface AskResponse {
  reply: ChatMessage;
  category: string;
  citations: Array<Record<string, unknown>>;
  escalation_review_id: number | null;
  scope_note: string;
}

export interface NotificationRecord {
  id: number;
  notification_type: string;
  title: string;
  body: string;
  channel: string;
  delivery_status: string;
  delivery_error: string | null;
  case_id: number | null;
  task_id: number | null;
  read_at: string | null;
  created_at: string;
}

export interface AuditEntry {
  id: number;
  created_at: string;
  action: string;
  actor_user_id: number | null;
  actor_role: string | null;
  actor_label: string | null;
  hospital_id: number | null;
  patient_id: number | null;
  object_type: string | null;
  object_id: string | null;
  summary: string;
  meta: Record<string, unknown> | null;
  correlation_id: string | null;
  success: boolean;
}

export interface AdminUser {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  is_demo_account: boolean;
  preferred_language: string;
  last_login_at: string | null;
  created_at: string;
  hospital_ids: number[];
}

export interface SystemHealth {
  environment: string;
  database: Record<string, string>;
  row_counts: Record<string, number>;
  extraction_engine: string;
  gemini_configured: boolean;
  notice: string;
}
