import { Dialog } from "@/components/ui/dialog";
import { ExecutionProgress } from "@/features/execution/components/ExecutionProgress";
import { ExecutionResultsTable } from "@/features/execution/components/ExecutionResultsTable";
import type { Execution } from "@/features/execution/types";
import type { Assessment } from "@/features/assessments/types";

interface ExecutionDetailsDialogProps {
  open: boolean;
  onClose: () => void;
  assessment?: Assessment;
  execution?: Execution;
}

function formatTimestamp(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function ExecutionDetailsDialog({
  open,
  onClose,
  assessment,
  execution,
}: ExecutionDetailsDialogProps) {
  if (!assessment || !execution) return null;

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Execution Results"
      description={assessment.name}
      className="max-w-2xl"
    >
      <div className="space-y-5">
        <ExecutionProgress status={execution.status} progress={execution.progress} />

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-md border border-border bg-surface/60 p-2.5">
            <p className="text-[11px] text-muted-foreground">Target</p>
            <p className="truncate text-sm font-medium text-foreground">
              {assessment.target_name}
            </p>
          </div>
          <div className="rounded-md border border-border bg-surface/60 p-2.5">
            <p className="text-[11px] text-muted-foreground">Payloads</p>
            <p className="text-sm font-medium text-foreground">
              {execution.completed_payloads} / {execution.total_payloads}
            </p>
          </div>
          <div className="rounded-md border border-border bg-surface/60 p-2.5">
            <p className="text-[11px] text-muted-foreground">Started</p>
            <p className="text-sm font-medium text-foreground">
              {formatTimestamp(execution.started_at)}
            </p>
          </div>
          <div className="rounded-md border border-border bg-surface/60 p-2.5">
            <p className="text-[11px] text-muted-foreground">Completed</p>
            <p className="text-sm font-medium text-foreground">
              {formatTimestamp(execution.completed_at)}
            </p>
          </div>
        </div>

        <div className="space-y-2">
          <h3 className="text-sm font-medium text-foreground">Payload Results</h3>
          <ExecutionResultsTable results={execution.results} />
        </div>
      </div>
    </Dialog>
  );
}