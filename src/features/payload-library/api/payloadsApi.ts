import { apiRequest } from "@/lib/api/client";
import type {
  Payload,
  PayloadCreateInput,
  PayloadListResponse,
  PayloadUpdateInput,
} from "@/features/payload-library/types";

const BASE_PATH = "/api/v1/payloads";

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