import { Dialog } from "@/components/ui/dialog";
import { UserForm } from "@/features/users/components/UserForm";
import type { UserCreateInput } from "@/features/users/types";

interface UserFormDialogProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (values: UserCreateInput) => Promise<boolean>;
}

export function UserFormDialog({ open, onClose, onSubmit }: UserFormDialogProps) {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Add User"
      description="Create an account. There's no self-signup -- this is the only way in."
    >
      <UserForm submitLabel="Add User" onSubmit={onSubmit} onCancel={onClose} />
    </Dialog>
  );
}
