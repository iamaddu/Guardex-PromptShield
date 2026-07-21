import { apiRequest } from "@/lib/api/client";
import type {
  Target,
  TargetCreateInput,
  TargetListResponse,
  TargetUpdateInput,
} from "@/features/targets/types";

const BASE_PATH = "/api/v1/targets";

export function fetchTargets(): Promise<TargetListResponse> {
  return apiRequest<TargetListResponse>(BASE_PATH);
}

export function createTarget(payload: TargetCreateInput): Promise<Target> {
  return apiRequest<Target>(BASE_PATH, {
    method: "POST",
    body: payload,
  });
}

export function updateTarget(id: string, payload: TargetUpdateInput): Promise<Target> {
  return apiRequest<Target>(`${BASE_PATH}/${id}`, {
    method: "PUT",
    body: payload,
  });
}

export function deleteTarget(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, {
    method: "DELETE",
  });
}
