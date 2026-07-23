export interface AnalyticsCount {
  label: string;
  count: number;
}

export interface TargetAnalytics {
  target_name: string;
  executions: number;
  completed: number;
  failed: number;
}

export interface PayloadCategoryAnalytics {
  category: string;
  usage_count: number;
}

export interface AnalyticsResponse {
  executions_over_time: AnalyticsCount[];
  severity_distribution: AnalyticsCount[];
  verdict_distribution: AnalyticsCount[];
  success_failed_executions: AnalyticsCount[];
  target_statistics: TargetAnalytics[];
  payload_category_usage: PayloadCategoryAnalytics[];
}
