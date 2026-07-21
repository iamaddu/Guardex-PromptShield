import { Dialog } from "@/components/ui/dialog";
import { TargetForm } from "@/features/targets/components/TargetForm";
import type { Target, TargetCreateInput } from "@/features/targets/types";

interface TargetFormDialogProps {
  open: boolean;
  onClose: () => void;
  target?: Target;
  onSubmit: (values: TargetCreateInput) => Promise<boolean>;
}

export function TargetFormDialog({ open, onClose, target, onSubmit }: TargetFormDialogProps) {
  const isEdit = Boolean(target);

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEdit ? "Edit Target" : "Add Target"}
      description={
        isEdit
          ? "Update the details for this registered chatbot."
          : "Register a chatbot or LLM endpoint to test against."
      }
    >
      <TargetForm
        key={target?.id ?? "new"}
        initialValues={target}
        submitLabel={isEdit ? "Save Changes" : "Add Target"}
        onSubmit={onSubmit}
        onCancel={onClose}
      />
    </Dialog>
  );
}
