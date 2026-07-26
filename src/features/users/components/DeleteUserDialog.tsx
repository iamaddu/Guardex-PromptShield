import { useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { ManagedUser } from "@/features/users/types";

interface DeleteUserDialogProps {
  open: boolean;
  onClose: () => void;
  user?: ManagedUser;
  onConfirm: (user: ManagedUser) => Promise<boolean>;
}

export function DeleteUserDialog({ open, onClose, user, onConfirm }: DeleteUserDialogProps) {
  const [isDeleting, setIsDeleting] = useState(false);

  if (!user) return null;

  async function handleConfirm() {
    if (!user) return;
    setIsDeleting(true);
    const success = await onConfirm(user);
    setIsDeleting(false);
    if (success) onClose();
  }

  return (
    <Dialog open={open} onClose={onClose} title="Delete User" className="max-w-md">
      <p className="text-sm text-muted-foreground">
        Are you sure you want to delete{" "}
        <span className="font-medium text-foreground">"{user.email}"</span>? This immediately
        revokes their access and cannot be undone.
      </p>
      <div className="mt-5 flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button variant="secondary" onClick={onClose} disabled={isDeleting}>
          Cancel
        </Button>
        <Button variant="destructive" onClick={handleConfirm} disabled={isDeleting}>
          {isDeleting ? "Deleting…" : "Delete User"}
        </Button>
      </div>
    </Dialog>
  );
}
