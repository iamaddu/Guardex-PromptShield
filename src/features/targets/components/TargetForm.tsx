import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup } from "@/components/ui/toggle-group";
import type { Target, TargetCreateInput } from "@/features/targets/types";

export interface TargetFormValues {
  name: string;
  description: string;
  chatbot_url: string;
  auth_required: boolean;
  status: "active" | "inactive";
}

interface TargetFormProps {
  initialValues?: Target;
  submitLabel: string;
  onSubmit: (values: TargetCreateInput) => Promise<boolean>;
  onCancel: () => void;
}

function toFormValues(target?: Target): TargetFormValues {
  return {
    name: target?.name ?? "",
    description: target?.description ?? "",
    chatbot_url: target?.chatbot_url ?? "",
    auth_required: target?.auth_required ?? false,
    status: target?.status ?? "active",
  };
}

function isValidUrl(value: string): boolean {
  if (!/^https?:\/\//.test(value)) return false;
  try {
    // eslint-disable-next-line no-new
    new URL(value);
    return true;
  } catch {
    return false;
  }
}

export function TargetForm({ initialValues, submitLabel, onSubmit, onCancel }: TargetFormProps) {
  const [values, setValues] = useState<TargetFormValues>(toFormValues(initialValues));
  const [errors, setErrors] = useState<Partial<Record<keyof TargetFormValues, string>>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  function validate(current: TargetFormValues): Partial<Record<keyof TargetFormValues, string>> {
    const next: Partial<Record<keyof TargetFormValues, string>> = {};

    const trimmedName = current.name.trim();
    if (!trimmedName) {
      next.name = "Target name is required.";
    } else if (trimmedName.length < 2) {
      next.name = "Target name must be at least 2 characters.";
    } else if (trimmedName.length > 200) {
      next.name = "Target name must be under 200 characters.";
    }

    const trimmedUrl = current.chatbot_url.trim();
    if (!trimmedUrl) {
      next.chatbot_url = "Chatbot URL is required.";
    } else if (!isValidUrl(trimmedUrl)) {
      next.chatbot_url = "Enter a valid URL starting with http:// or https://.";
    }

    if (current.description.length > 1000) {
      next.description = "Description must be under 1000 characters.";
    }

    return next;
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const validationErrors = validate(values);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) return;

    setIsSubmitting(true);
    const success = await onSubmit({
      name: values.name.trim(),
      description: values.description.trim() || null,
      chatbot_url: values.chatbot_url.trim(),
      auth_required: values.auth_required,
      status: values.status,
    });
    setIsSubmitting(false);
    if (success) onCancel();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-1.5">
        <label htmlFor="target-name" className="text-sm font-medium text-foreground">
          Target Name
        </label>
        <Input
          id="target-name"
          value={values.name}
          onChange={(e) => setValues((v) => ({ ...v, name: e.target.value }))}
          placeholder="e.g. Support Bot"
          aria-invalid={Boolean(errors.name)}
        />
        {errors.name ? <p className="text-xs text-destructive">{errors.name}</p> : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="target-description" className="text-sm font-medium text-foreground">
          Description
        </label>
        <Textarea
          id="target-description"
          value={values.description}
          onChange={(e) => setValues((v) => ({ ...v, description: e.target.value }))}
          placeholder="What is this chatbot used for?"
          rows={3}
          aria-invalid={Boolean(errors.description)}
        />
        {errors.description ? (
          <p className="text-xs text-destructive">{errors.description}</p>
        ) : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="target-url" className="text-sm font-medium text-foreground">
          Chatbot URL
        </label>
        <Input
          id="target-url"
          value={values.chatbot_url}
          onChange={(e) => setValues((v) => ({ ...v, chatbot_url: e.target.value }))}
          placeholder="https://chat.example.com"
          aria-invalid={Boolean(errors.chatbot_url)}
        />
        {errors.chatbot_url ? (
          <p className="text-xs text-destructive">{errors.chatbot_url}</p>
        ) : null}
      </div>

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1.5">
          <p className="text-sm font-medium text-foreground">Authentication Required</p>
          <ToggleGroup
            name="Authentication Required"
            value={values.auth_required ? "yes" : "no"}
            onChange={(val) => setValues((v) => ({ ...v, auth_required: val === "yes" }))}
            options={[
              { label: "Yes", value: "yes" },
              { label: "No", value: "no" },
            ]}
          />
        </div>

        <div className="space-y-1.5">
          <p className="text-sm font-medium text-foreground">Status</p>
          <ToggleGroup
            name="Status"
            value={values.status}
            onChange={(val) => setValues((v) => ({ ...v, status: val as "active" | "inactive" }))}
            options={[
              { label: "Active", value: "active" },
              { label: "Inactive", value: "inactive" },
            ]}
          />
        </div>
      </div>

      <div className="flex items-center justify-end gap-2 border-t border-border pt-4">
        <Button type="button" variant="secondary" onClick={onCancel} disabled={isSubmitting}>
          Cancel
        </Button>
        <Button type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Saving…" : submitLabel}
        </Button>
      </div>
    </form>
  );
}
