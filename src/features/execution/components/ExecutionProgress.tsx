import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Progress, type ProgressProps } from "@/components/ui/progress";
import type { ExecutionStatus } from "@/features/execution/types";

interface ExecutionProgressProps {
  status: ExecutionStatus;
  progress: number;
}

const STATUS_BADGE_VARIANT: Record<ExecutionStatus, NonNullable<BadgeProps["variant"]>> = {
  Queued: "info",
  Running: "medium",
  Completed: "low",
  Failed: "critical",
};

const STATUS_PROGRESS_VARIANT: Record<ExecutionStatus, NonNullable<ProgressProps["variant"]>> = {
  Queued: "info",
  Running: "medium",
  Completed: "low",
  Failed: "critical",
};

export function ExecutionProgress({ status, progress }: ExecutionProgressProps) {
  return (
    <div className="w-full space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <Badge variant={STATUS_BADGE_VARIANT[status]}>{status}</Badge>
        <span className="text-xs text-muted-foreground">{progress}%</span>
      </div>
      <Progress value={progress} variant={STATUS_PROGRESS_VARIANT[status]} />
    </div>
  );
}