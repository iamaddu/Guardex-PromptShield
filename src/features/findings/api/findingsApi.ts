import { apiRequest } from "@/lib/api/client";
import type { FindingListResponse } from "@/features/findings/types";

const BASE_PATH = "/api/v1/findings";

export function fetchFindings(): Promise<FindingListResponse> {
  return apiRequest<FindingListResponse>(BASE_PATH);
}