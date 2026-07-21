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

/** Starts a new (simulated) run for the given assessment. Returns immediately with status "Running". */
export function startExecution(assessmentId: string): Promise<ExecutionSummary> {
  return apiRequest<ExecutionSummary>(`${BASE_PATH}/start/${assessmentId}`, {
    method: "POST",
  });
}