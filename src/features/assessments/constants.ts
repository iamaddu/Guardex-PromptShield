import type { AssessmentStatus } from "@/features/assessments/types";

export const ASSESSMENT_STATUSES: AssessmentStatus[] = ["queued", "running", "completed", "failed"];

export const STATUS_LABEL: Record<AssessmentStatus, string> = {
  queued: "Queued",
  running: "Running",
  completed: "Completed",
  failed: "Failed",
};

export const STATUS_BADGE_VARIANT: Record<AssessmentStatus, "secondary" | "default" | "low" | "critical"> = {
  queued: "secondary",
  running: "default",
  completed: "low",
  failed: "critical",
};