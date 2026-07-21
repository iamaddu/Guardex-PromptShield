import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { Payload } from "@/features/payload-library/types";

interface DeletePayloadDialogProps {
  open: boolean;
  onClose: () => void;
  payload?: Payload;
  onConfirm: (payload: Payload) => Promise<boolean>;
}

export function DeletePayloadDialog({
  open,
  onClose,
  payload,
  onConfirm,
}: DeletePayloadDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  if (!payload) return null;

  async function handleConfirm() {
    if (!payload) return;
    setIsDeleting(true);
    const success = await onConfirm(payload);
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete Payload" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Are you sure you want to delete{" "}
        <span className="font-medium text-foreground">"{payload.name}"</span>? This action cannot
        be undone.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : "Delete Payload"}
        </Button>
      </div>
    </Dialog>
  );
}