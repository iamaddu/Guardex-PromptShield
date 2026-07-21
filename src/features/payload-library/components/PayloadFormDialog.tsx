import { Dialog } from "@/components/ui/dialog";
import { PayloadForm } from "@/features/payload-library/components/PayloadForm";
import type { Payload, PayloadCreateInput } from "@/features/payload-library/types";

interface PayloadFormDialogProps {
  open: boolean;
  onClose: () => void;
  payload?: Payload;
  onSubmit: (values: PayloadCreateInput) => Promise<boolean>;
}

export function PayloadFormDialog({ open, onClose, payload, onSubmit }: PayloadFormDialogProps) {
  const isEdit = Boolean(payload);

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEdit ? "Edit Payload" : "Add Payload"}
      description={
        isEdit
          ? "Update the details for this catalogued test case."
          : "Add a new test-case prompt to the payload library."
      }
      className="max-w-xl"
    >
      <PayloadForm
        key={payload?.id ?? "new"}
        initialValues={payload}
        submitLabel={isEdit ? "Save Changes" : "Add Payload"}
        onSubmit={onSubmit}
        onCancel={onClose}
      />
    </Dialog>
  );
}