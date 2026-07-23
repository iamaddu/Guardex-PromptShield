import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { ReportListItem } from "@/features/reports/types";

interface DeleteReportDialogProps {
  open: boolean;
  onClose: () => void;
  report?: ReportListItem;
  onConfirm: (report: ReportListItem) => Promise<boolean>;
}

export function DeleteReportDialog({
  open,
  onClose,
  report,
  onConfirm,
}: DeleteReportDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  if (!report) return null;
  const currentReport = report;

  async function handleConfirm() {
    setIsDeleting(true);
    const success = await onConfirm(currentReport);
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete Report" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Delete the report for{" "}
        <span className="font-medium text-foreground">"{report.assessment_name}"</span>? This
        removes only the report. The assessment, execution, findings, payloads, and target will
        remain available.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : "Delete Report"}
        </Button>
      </div>
    </Dialog>
  );
}