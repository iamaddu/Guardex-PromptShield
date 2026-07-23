import { apiRequest } from "@/lib/api/client";
import type { AnalyticsResponse } from "@/features/analytics/types";

const BASE_PATH = "/api/v1/analytics";

export function fetchAnalytics(): Promise<AnalyticsResponse> {
  return apiRequest<AnalyticsResponse>(BASE_PATH);
}
