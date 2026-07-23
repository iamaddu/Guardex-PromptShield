import { apiRequest } from "@/lib/api/client";
import type {
  Execution,
  ExecutionListResponse,
  ExecutionSummary,
} from "@/features/execution/types";

const BASE_PATH = "/api/v1/executions";

export function fetchExecutions(): Promise<ExecutionListResponse> {
  return apiRequest<ExecutionListResponse>(BASE_PATH);
}

export function fetchExecution(id: string): Promise<Execution> {
  return apiRequest<Execution>(`${BASE_PATH}/${id}`);
}

export function deleteExecution(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, { method: "DELETE" });
}

export async function downloadExecutionJson(
  execution: Execution,
  filenameHint?: string
): Promise<void> {
  const blob = new Blob([JSON.stringify(execution, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filenameHint ? `${filenameHint}.json` : `promptshield-execution-${execution.id}.json`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

/** Starts a new (simulated) run for the given assessment. Returns immediately with status "Running". */
export function startExecution(assessmentId: string): Promise<ExecutionSummary> {
  return apiRequest<ExecutionSummary>(`${BASE_PATH}/start/${assessmentId}`, {
    method: "POST",
  });
}