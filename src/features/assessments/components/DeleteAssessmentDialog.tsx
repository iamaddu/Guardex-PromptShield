import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { Assessment } from "@/features/assessments/types";

interface DeleteAssessmentDialogProps {
  open: boolean;
  onClose: () => void;
  assessment?: Assessment;
  onConfirm: (assessment: Assessment) => Promise<boolean>;
}

export function DeleteAssessmentDialog({
  open,
  onClose,
  assessment,
  onConfirm,
}: DeleteAssessmentDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  if (!assessment) return null;

  async function handleConfirm() {
    if (!assessment) return;
    setIsDeleting(true);
    const success = await onConfirm(assessment);
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete Assessment" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Are you sure you want to delete{" "}
        <span className="font-medium text-foreground">"{assessment.name}"</span>? This action
        cannot be undone.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : "Delete Assessment"}
        </Button>
      </div>
    </Dialog>
  );
}