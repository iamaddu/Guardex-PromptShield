import { apiRequest } from "@/lib/api/client";
import type {
  Payload,
  PayloadBulkOperationResult,
  PayloadCreateInput,
  PayloadListResponse,
  PayloadStatus,
  PayloadUpdateInput,
  PayloadVersionListResponse,
} from "@/features/payload-library/types";

const BASE_PATH = "/payloads";

export function fetchPayloads(): Promise<PayloadListResponse> {
  return apiRequest<PayloadListResponse>(BASE_PATH);
}

export function createPayload(payload: PayloadCreateInput): Promise<Payload> {
  return apiRequest<Payload>(BASE_PATH, {
    method: "POST",
    body: payload,
  });
}

export function updatePayload(id: string, payload: PayloadUpdateInput): Promise<Payload> {
  return apiRequest<Payload>(`${BASE_PATH}/${id}`, {
    method: "PUT",
    body: payload,
  });
}

export function deletePayload(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, {
    method: "DELETE",
  });
}

/** Admin only. Moves a pending_approval payload (typically from an ingestion sync) to active. */
export function approvePayload(id: string): Promise<Payload> {
  return apiRequest<Payload>(`${BASE_PATH}/${id}/approve`, { method: "POST" });
}

/** Admin only. Moves a pending_approval payload to disabled rather than deleting it. */
export function rejectPayload(id: string): Promise<Payload> {
  return apiRequest<Payload>(`${BASE_PATH}/${id}/reject`, { method: "POST" });
}

export function fetchPayloadVersions(id: string): Promise<PayloadVersionListResponse> {
  return apiRequest<PayloadVersionListResponse>(`${BASE_PATH}/${id}/versions`);
}

/** Admin/Analyst, same as any other edit. Restores content fields and creates a new version. */
export function rollbackPayload(id: string, version: number): Promise<Payload> {
  return apiRequest<Payload>(`${BASE_PATH}/${id}/versions/${version}/rollback`, { method: "POST" });
}

/** Admin/Analyst, same as a single PUT. Sets status on every listed payload independently -- see PayloadBulkOperationResult. */
export function bulkUpdatePayloadStatus(
  payloadIds: string[],
  status: PayloadStatus
): Promise<PayloadBulkOperationResult> {
  return apiRequest<PayloadBulkOperationResult>(`${BASE_PATH}/bulk/status`, {
    method: "POST",
    body: { payload_ids: payloadIds, status },
  });
}

/** Admin/Analyst. Deletes every listed payload independently -- see PayloadBulkOperationResult. */
export function bulkDeletePayloads(payloadIds: string[]): Promise<PayloadBulkOperationResult> {
  return apiRequest<PayloadBulkOperationResult>(`${BASE_PATH}/bulk/delete`, {
    method: "POST",
    body: { payload_ids: payloadIds },
  });
}