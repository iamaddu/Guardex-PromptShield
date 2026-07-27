export type IngestionRunStatus = "running" | "success" | "failed";

/** One past sync run against an external source, as returned by the API. */
export interface IngestionRun {
  id: string;
  source: string;
  triggered_by: string | null;
  status: IngestionRunStatus;
  fetched_count: number;
  created_count: number;
  duplicate_count: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

/** An external payload source on the ingestion roadmap, with its most recent run if any. */
export interface ExternalSource {
  key: string;
  label: string;
  description: string;
  homepage_url: string;
  /** False for sources on the roadmap that don't have a working fetcher yet -- syncing returns a 501. */
  implemented: boolean;
  last_run: IngestionRun | null;
}

export interface ExternalSourceListResponse {
  items: ExternalSource[];
  count: number;
}

export interface IngestionRunListResponse {
  items: IngestionRun[];
  count: number;
}
