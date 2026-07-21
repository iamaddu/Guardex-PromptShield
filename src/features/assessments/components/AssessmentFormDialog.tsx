import { Dialog } from "@/components/ui/dialog";
import { AssessmentForm } from "@/features/assessments/components/AssessmentForm";
import type { Assessment, AssessmentCreateInput } from "@/features/assessments/types";

interface AssessmentFormDialogProps {
  open: boolean;
  onClose: () => void;
  assessment?: Assessment;
  onSubmit: (values: AssessmentCreateInput) => Promise<boolean>;
}

export function AssessmentFormDialog({
  open,
  onClose,
  assessment,
  onSubmit,
}: AssessmentFormDialogProps) {
  const isEdit = Boolean(assessment);

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEdit ? "Edit Assessment" : "New Assessment"}
      description={
        isEdit
          ? "Update the target, payload selection, or results for this assessment."
          : "Pair a target with one or more payloads to scope a new assessment."
      }
      className="max-w-xl"
    >
      <AssessmentForm
        key={assessment?.id ?? "new"}
        initialValues={assessment}
        submitLabel={isEdit ? "Save Changes" : "Create Assessment"}
        onSubmit={onSubmit}
        onCancel={onClose}
      />
    </Dialog>
  );
}