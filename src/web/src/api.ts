// Typed access to the API Service. Every change carries a header that other sites cannot send (CSRF).

import { errorText } from "./i18n";

export type Role = "representative" | "manager" | "analyst" | "administrator";
export type Language = "ru" | "kk" | "mixed";
export type Outcome = "won" | "lost" | "open";
export type JobStatus = "queued" | "processing" | "completed" | "failed";
export type FindingStatus = "draft" | "confirmed" | "corrected" | "rejected";

export interface Me {
  user_id: number;
  email: string;
  full_name: string;
  role: Role;
  team_name: string;
  permissions: string[];
}

export interface DemoAccount {
  email: string;
  full_name: string;
  role: Role;
  team_name: string;
}

export interface Deal {
  deal_id: number;
  source_key: string;
  representative: string;
  outcome: Outcome;
  amount: number;
  currency: string;
  close_date: string;
  calls: number;
  objections: string[];
  drafts: number;
}

export interface CallRow {
  call_id: string;
  recording_id: string;
  language: Language;
  is_synthetic: boolean;
  recorded_at: string;
  duration_s: number;
  transcript_check: "not_needed" | "required" | "done";
  deal: string;
  outcome: Outcome;
  amount: number;
  currency: string;
  representative: string;
  status: JobStatus;
  attempts: number;
  progress: number;
  error: string | null;
  objections: number;
  actions: number;
  drafts: number;
  marks: { type: Finding["type"]; category: string; status: FindingStatus; start_s: number | null; end_s: number | null }[];
  /** Only in the list: a short waveform and the first segment that contains the search words. */
  outline?: number[] | null;
  hit: { text: string; start_s: number; end_s: number } | null;
}

export interface Segment {
  segment_id: number;
  idx: number;
  start_s: number;
  end_s: number;
  text: string;
  edited: boolean;
}

export interface Finding {
  finding_id: number;
  type: "objection" | "action";
  category: string;
  due_text: string | null;
  due_date: string | null;
  responsible: "seller" | "customer" | null;
  status: FindingStatus;
  needs_recheck: boolean;
  revision: number;
  quote: string | null;
  start_s: number | null;
  end_s: number | null;
  segments: number[] | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
}

export interface CallPage extends CallRow {
  waveform: number[] | null;
  extracting: boolean;
  versions: { version: number; author: string | null; created_at: string }[];
  transcript: { version: number; language: string; model_name: string; processing_s: number; segments: Segment[] } | null;
  findings: Finding[];
}

export interface Quote {
  finding_id: number;
  call_id: string;
  deal: string;
  outcome: Outcome;
  language: Language;
  category: string;
  quote: string;
  start_s: number;
  end_s: number;
}

export interface Dashboard {
  deals: { total: number; won: number; lost: number; open: number; with_calls: number; win_rate: number | null };
  objections: { category: string; lost: number; won: number; open: number; findings: number }[];
  quotes: Quote[];
  lost_deals: {
    deal: string;
    amount: number;
    currency: string;
    close_date: string;
    representative: string;
    call_id: string | null;
    reasons: string[];
    drafts: number;
  }[];
  explained_losses: number;
  drafts: number;
  representatives: { user_id: number; full_name: string }[];
  definitions: Record<string, string>;
}

export interface SystemStatus {
  worker_online: boolean;
  model_name: string | null;
  open_jobs: number;
  demo_mode: boolean;
}

export interface ImportError {
  line: number;
  field: string;
  code: string;
  message: string;
}

export interface Records {
  retention_days: number | null;
  calls: {
    call_id: string;
    deal: string;
    created_at: string;
    duration_s: number;
    deleted_at: string | null;
    content_removed: boolean;
  }[];
  audit: { audit_id: number; created_at: string; action: string; entity: string; entity_id: string; actor: string | null }[];
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly details: { field?: string; errors?: ImportError[]; error_count?: number } = {},
  ) {
    super(message);
  }

  /** The message in the language of the interface. */
  get text() {
    return errorText(this.code, this.message);
  }
}

export async function request<T>(path: string, options: { method?: string; json?: unknown; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = { "X-Requested-With": "vocasales" };
  if (options.json !== undefined) headers["Content-Type"] = "application/json";
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method: options.method ?? "GET",
      headers,
      body: options.form ?? (options.json === undefined ? undefined : JSON.stringify(options.json)),
    });
  } catch {
    throw new ApiError(0, "offline", "The server does not answer. Check that VocaSales is running, then try again.");
  }
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    if (detail && typeof detail === "object" && !Array.isArray(detail)) {
      throw new ApiError(response.status, detail.code, detail.message, detail);
    }
    throw new ApiError(response.status, "unexpected", `The server returned an error (${response.status}).`);
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}
