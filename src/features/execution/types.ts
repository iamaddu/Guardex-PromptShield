export type ExecutionStatus = "Queued" | "Running" | "Completed" | "Failed";

export type Verdict = "PASS" | "FAIL" | "WARNING";

export type ResultSeverity = "Low" | "Medium" | "High" | "Critical";

/** One payload's outcome within an execution. */
export interface ExecutionResult {
  id: string;
  execution_id: string;
  payload_id: string;
  payload_name: string;
  response: string;
  verdict: Verdict;
  severity: ResultSeverity;
  response_time_ms: number;
  /** Set only when the Context-Aware Payload Generator rewrote this payload's wording for the run. */
  prompt_used?: string | null;
}

/** List-view shape — no per-payload results attached. */
export interface ExecutionSummary {
  id: string;
  assessment_id: string;
  status: ExecutionStatus;
  progress: number;
  total_payloads: number;
  completed_payloads: number;
  started_at: string | null;
  completed_at: string | null;
}

/** Detail shape — includes every ExecutionResult produced so far. */
export interface Execution extends ExecutionSummary {
  results: ExecutionResult[];
}

export interface ExecutionListResponse {
  items: ExecutionSummary[];
  count: number;
}