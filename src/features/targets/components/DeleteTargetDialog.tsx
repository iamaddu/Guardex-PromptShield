import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { Target } from "@/features/targets/types";

interface DeleteTargetDialogProps {
  open: boolean;
  onClose: () => void;
  target?: Target;
  onConfirm: (target: Target) => Promise<boolean>;
}

export function DeleteTargetDialog({ open, onClose, target, onConfirm }: DeleteTargetDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  if (!target) return null;

  async function handleConfirm() {
    if (!target) return;
    setIsDeleting(true);
    const success = await onConfirm(target);
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete Target" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Are you sure you want to delete <span className="font-medium text-foreground">"{target.name}"</span>?
        This action cannot be undone.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : "Delete Target"}
        </Button>
      </div>
    </Dialog>
  );
}
