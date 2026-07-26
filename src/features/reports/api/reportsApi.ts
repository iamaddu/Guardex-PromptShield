import { apiRequest, fetchWithAuth, ApiError } from "@/lib/api/client";
import type { ReportDetail, ReportListResponse } from "@/features/reports/types";

const BASE_PATH = "/reports";

export function fetchReports(): Promise<ReportListResponse> {
  return apiRequest<ReportListResponse>(BASE_PATH);
}

export function fetchReport(id: string): Promise<ReportDetail> {
  return apiRequest<ReportDetail>(`${BASE_PATH}/${id}`);
}

export function deleteReport(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, {
    method: "DELETE",
  });
}

export function generateReport(assessmentId: string): Promise<ReportDetail> {
  return apiRequest<ReportDetail>(`${BASE_PATH}/generate/${assessmentId}`, {
    method: "POST",
  });
}

/**
 * Downloads a report's PDF and saves it via the browser, rather than
 * just linking to the raw endpoint — this lets the caller show a
 * loading state and surface a proper error if the request fails,
 * consistent with every other feature's error handling instead of a
 * bare `<a href>` navigation.
 *
 * Not built on `apiRequest` (that helper always parses JSON) — uses
 * `fetchWithAuth` instead, which gives the same credentialed,
 * refresh-and-retry-on-401 behavior but returns the raw `Response` so
 * the binary PDF body can be read as a blob.
 */
export async function downloadReportPdf(id: string, filenameHint?: string): Promise<void> {
  const apiBaseUrl = import.meta.env.VITE_API_BASE_URL;
  const response = await fetchWithAuth(`${apiBaseUrl}${BASE_PATH}/${id}/pdf`);

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}.`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      // response wasn't JSON (e.g. a plain 500) -- keep the fallback message
    }
    throw new ApiError(detail, response.status);
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filenameHint ? `${filenameHint}.pdf` : `promptshield-report-${id}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}