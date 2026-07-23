export type FindingSeverity = "Low" | "Medium" | "High" | "Critical";

export interface Finding {
  id: string;
  execution_result_id: string;
  title: string;
  description: string;
  owasp_category: string;
  severity: FindingSeverity;
  confidence: number;
  evidence: string;
  recommendation: string;
  status: "Open" | "Resolved" | "Accepted Risk" | "False Positive";
  created_at: string;
}

export interface FindingListResponse {
  items: Finding[];
  count: number;
}