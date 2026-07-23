import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { ExecutionSummary } from "@/features/execution/types";

interface DeleteExecutionDialogProps {
  open: boolean;
  onClose: () => void;
  execution?: ExecutionSummary;
  onConfirm: (execution: ExecutionSummary) => Promise<boolean>;
}

export function DeleteExecutionDialog({
  open,
  onClose,
  execution,
  onConfirm,
}: DeleteExecutionDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  if (!execution) return null;
  const currentExecution = execution;

  async function handleConfirm() {
    setIsDeleting(true);
    const success = await onConfirm(currentExecution);
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete Execution" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Delete this execution and its history? The assessment, target, payloads, and any reports
        will remain available.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : "Delete Execution"}
        </Button>
      </div>
    </Dialog>
  );
}