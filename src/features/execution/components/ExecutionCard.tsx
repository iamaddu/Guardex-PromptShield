import { PlayCircle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { ExecutionProgress } from "@/features/execution/components/ExecutionProgress";
import { useExecutionRun } from "@/features/execution/hooks/useExecutionRun";
import type { Execution } from "@/features/execution/types";
import type { Assessment } from "@/features/assessments/types";

interface ExecutionCardProps {
  assessment: Assessment;
  onSettled: () => void;
  onViewResults: (assessment: Assessment, execution: Execution) => void;
}

function riskVariant(score: number | null): NonNullable<BadgeProps["variant"]> {
  if (score === null) return "low";
  if (score >= 75) return "critical";
  if (score >= 50) return "high";
  if (score >= 25) return "medium";
  return "low";
}

/**
 * The "Run Assessment" control embedded in each `AssessmentCard`.
 * Starts a (simulated) execution, polls it via `useExecutionRun`, and
 * renders Queued → Running → Completed inline with a progress bar.
 */
export function ExecutionCard({ assessment, onSettled, onViewResults }: ExecutionCardProps) {
  const { execution, isStarting, start } = useExecutionRun(onSettled);

  if (!execution) {
    return (
      <Button size="sm" onClick={() => start(assessment.id)} disabled={isStarting}>
        <PlayCircle className="mr-1.5 size-4" />
        {isStarting ? "Starting…" : "Run Assessment"}
      </Button>
    );
  }

  if (execution.status === "Failed") {
    return (
      <div className="flex w-full items-center justify-between gap-3">
        <Badge variant="critical">Execution Failed</Badge>
        <Button size="sm" variant="secondary" onClick={() => start(assessment.id)}>
          <RotateCcw className="mr-1.5 size-3.5" />
          Retry
        </Button>
      </div>
    );
  }

  if (execution.status === "Completed") {
    return (
      <div className="w-full space-y-2">
        <ExecutionProgress status={execution.status} progress={execution.progress} />
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <span>{execution.completed_payloads} payloads</span>
            <Badge variant={riskVariant(assessment.risk_score)}>
              Risk {assessment.risk_score === null ? "—" : assessment.risk_score.toFixed(0)}
            </Badge>
          </div>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => onViewResults(assessment, execution)}
          >
            View Results
          </Button>
        </div>
      </div>
    );
  }

  // Queued / Running
  return <ExecutionProgress status={execution.status} progress={execution.progress} />;
}