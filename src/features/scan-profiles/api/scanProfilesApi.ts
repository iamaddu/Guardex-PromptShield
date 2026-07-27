import { apiRequest } from "@/lib/api/client";
import type { ScanProfileKey, ScanProfileListResponse } from "@/features/scan-profiles/types";
import type { PayloadListResponse } from "@/features/payload-library/types";

const BASE_PATH = "/scan-profiles";

export function fetchScanProfiles(): Promise<ScanProfileListResponse> {
  return apiRequest<ScanProfileListResponse>(BASE_PATH);
}

/** Preview which active payloads a profile currently matches, e.g. to pre-check them in the Assessment form. Never errors on zero matches. */
export function fetchScanProfilePayloads(profileKey: ScanProfileKey): Promise<PayloadListResponse> {
  return apiRequest<PayloadListResponse>(`${BASE_PATH}/${profileKey}/payloads`);
}