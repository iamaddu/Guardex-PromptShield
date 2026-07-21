import { apiRequest } from "@/lib/api/client";
import type {
  Assessment,
  AssessmentCreateInput,
  AssessmentListResponse,
  AssessmentUpdateInput,
} from "@/features/assessments/types";

const BASE_PATH = "/api/v1/assessments";

export function fetchAssessments(): Promise<AssessmentListResponse> {
  return apiRequest<AssessmentListResponse>(BASE_PATH);
}

export function createAssessment(payload: AssessmentCreateInput): Promise<Assessment> {
  return apiRequest<Assessment>(BASE_PATH, {
    method: "POST",
    body: payload,
  });
}

export function updateAssessment(id: string, payload: AssessmentUpdateInput): Promise<Assessment> {
  return apiRequest<Assessment>(`${BASE_PATH}/${id}`, {
    method: "PUT",
    body: payload,
  });
}

export function deleteAssessment(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, {
    method: "DELETE",
  });
}