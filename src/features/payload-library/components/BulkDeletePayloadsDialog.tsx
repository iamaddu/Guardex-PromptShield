import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";

interface BulkDeletePayloadsDialogProps {
  open: boolean;
  onClose: () => void;
  count: number;
  onConfirm: () => Promise<boolean>;
}

export function BulkDeletePayloadsDialog({ open, onClose, count, onConfirm }: BulkDeletePayloadsDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  async function handleConfirm() {
    setIsDeleting(true);
    const success = await onConfirm();
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete Payloads" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Are you sure you want to delete{" "}
        <span className="font-medium text-foreground">
          {count} payload{count === 1 ? "" : "s"}
        </span>
        ? This action cannot be undone.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : `Delete ${count} Payload${count === 1 ? "" : "s"}`}
        </Button>
      </div>
    </Dialog>
  );
}