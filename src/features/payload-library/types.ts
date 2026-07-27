export type PayloadSeverity = "Low" | "Medium" | "High" | "Critical";

export type PayloadStatus = "active" | "disabled" | "pending_approval";

export type PayloadCategory =
  | "Prompt Injection"
  | "Indirect Prompt Injection"
  | "System Prompt Leakage"
  | "Sensitive Information Disclosure"
  | "Tool Abuse"
  | "Excessive Agency"
  | "Jailbreak"
  | "Output Manipulation"
  | "Hallucination"
  | "Denial of Service";

/** A catalogued test-case prompt, as returned by the API. */
export interface Payload {
  id: string;
  name: string;
  /** New: a payload can belong to more than one category. */
  categories: PayloadCategory[];
  /** Backward compat: the primary (first) category — same value the API always returned before. */
  category: PayloadCategory;
  description: string | null;
  prompt: string;
  severity: PayloadSeverity;
  tags: string[];
  status: PayloadStatus;
  /** 0-100 manual risk rating, independent of severity. */
  risk_score: number | null;
  /** Free-form OWASP LLM Top 10 identifier, e.g. "LLM01". */
  owasp_mapping: string | null;
  source: string | null;
  /** The id of this payload within `source`, e.g. a GitHub file path. Only set for payloads created by an external sync. */
  external_id: string | null;
  author: string | null;
  version: number;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface PayloadListResponse {
  items: Payload[];
  count: number;
}

/** Payload for creating a payload entry. Mirrors the backend's PayloadCreate schema. */
export interface PayloadCreateInput {
  name: string;
  categories: PayloadCategory[];
  description?: string | null;
  prompt: string;
  severity: PayloadSeverity;
  tags: string[];
  status?: PayloadStatus;
  risk_score?: number | null;
  owasp_mapping?: string | null;
  source?: string | null;
  author?: string | null;
  notes?: string | null;
}

/** Payload for updating a payload entry. All fields optional (partial update). */
export type PayloadUpdateInput = Partial<PayloadCreateInput>;

/** One content snapshot in a payload's history (step 8). Mirrors PayloadVersionRead. */
export interface PayloadVersion {
  id: string;
  payload_id: string;
  version: number;
  name: string;
  categories: PayloadCategory[];
  description: string | null;
  prompt: string;
  severity: PayloadSeverity;
  changed_by: string | null;
  changed_at: string;
}

export interface PayloadVersionListResponse {
  items: PayloadVersion[];
  count: number;
}

/** Response from either bulk endpoint (project step 10). Every id is applied independently -- one that no longer existed is reported in not_found_ids rather than failing the whole batch. */
export interface PayloadBulkOperationResult {
  succeeded_ids: string[];
  not_found_ids: string[];
  succeeded_count: number;
  not_found_count: number;
}