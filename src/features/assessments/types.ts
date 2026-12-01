export type AssessmentStatus = "queued" | "running" | "completed" | "failed";

/** A configured security assessment, as returned by the API. */
export interface Assessment {
  id: string;
  name: string;
  target_id: string;
  target_name: string;
  payload_ids: string[];
  payload_count: number;
  /** Opt-in: when true, the Context-Aware Payload Generator rewrites payload wording for this target at execution time. */
  use_context_aware_payloads: boolean;
  status: AssessmentStatus;
  risk_score: number | null;
  findings_count: number;
  created_at: string;
  updated_at: string;
}

export interface AssessmentListResponse {
  items: Assessment[];
  count: number;
}

/** Payload for creating an assessment. Mirrors the backend's AssessmentCreate schema. */
export interface AssessmentCreateInput {
  name: string;
  target_id: string;
  payload_ids: string[];
  use_context_aware_payloads?: boolean;
  status?: AssessmentStatus;
  risk_score?: number | null;
  findings_count?: number;
}

/** Payload for updating an assessment. All fields optional (partial update). */
export type AssessmentUpdateInput = Partial<AssessmentCreateInput>;