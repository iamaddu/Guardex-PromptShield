import { apiRequest } from "@/lib/api/client";
import type {
  ExternalSourceListResponse,
  IngestionRun,
  IngestionRunListResponse,
} from "@/features/ingestion/types";

const BASE_PATH = "/ingestion";

export function fetchExternalSources(): Promise<ExternalSourceListResponse> {
  return apiRequest<ExternalSourceListResponse>(`${BASE_PATH}/sources`);
}

export function fetchIngestionRuns(source?: string): Promise<IngestionRunListResponse> {
  const query = source ? `?source=${encodeURIComponent(source)}` : "";
  return apiRequest<IngestionRunListResponse>(`${BASE_PATH}/runs${query}`);
}

/** Admin/Analyst only on the backend -- fetches the source now and lands new payloads as pending_approval. */
export function syncSource(source: string): Promise<IngestionRun> {
  return apiRequest<IngestionRun>(`${BASE_PATH}/sources/${encodeURIComponent(source)}/sync`, {
    method: "POST",
  });
}
