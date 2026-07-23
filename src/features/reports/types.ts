export type RiskLevel = "SAFE" | "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface ReportScoreBreakdown {
  critical: number;
  high: number;
  medium: number;
  low: number;
  informational: number;
}

export interface ReportFindingContribution {
  finding: string;
  score: number;
}

export interface ReportFinding {
  id: string;
  title: string;
  description: string;
  owasp_category: string;
  severity: string;
  confidence: number;
  evidence: string;
  recommendation: string;
}

export interface ReportResult {
  payload_name: string;
  verdict: string;
  severity: string;
  confidence: number;
  response_time_ms: number;
}

/** Lightweight shape returned by GET /api/v1/reports (list view). */
export interface ReportListItem {
  id: string;
  assessment_id: string;
  assessment_name: string;
  target_name: string;
  execution_id: string;
  total_payloads: number;
  completed_payloads: number;
  risk_score: number;
  risk_level: RiskLevel;
  finding_count: number;
  generated_at: string;
}

/** Full shape returned by GET /api/v1/reports/{id} and the generate action. */
export interface ReportDetail {
  id: string;
  assessment_id: string;
  assessment_name: string;
  target_id: string;
  target_name: string;
  target_url: string;
  execution_id: string;
  total_payloads: number;
  completed_payloads: number;
  risk_score: number;
  risk_level: RiskLevel;
  score_breakdown: ReportScoreBreakdown;
  finding_contributions: ReportFindingContribution[];
  findings: ReportFinding[];
  results: ReportResult[];
  generated_at: string;
}

export interface ReportListResponse {
  items: ReportListItem[];
  count: number;
}