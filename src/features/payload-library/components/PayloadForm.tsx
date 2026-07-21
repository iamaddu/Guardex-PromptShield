import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { ToggleGroup } from "@/components/ui/toggle-group";
import {
  PAYLOAD_CATEGORIES,
  PAYLOAD_SEVERITIES,
  SEVERITY_LABEL,
} from "@/features/payload-library/constants";
import type {
  Payload,
  PayloadCategory,
  PayloadCreateInput,
  PayloadSeverity,
} from "@/features/payload-library/types";

export interface PayloadFormValues {
  name: string;
  category: PayloadCategory;
  description: string;
  prompt: string;
  severity: PayloadSeverity;
  tagsInput: string;
}

interface PayloadFormProps {
  initialValues?: Payload;
  submitLabel: string;
  onSubmit: (values: PayloadCreateInput) => Promise<boolean>;
  onCancel: () => void;
}

function toFormValues(payload?: Payload): PayloadFormValues {
  return {
    name: payload?.name ?? "",
    category: payload?.category ?? PAYLOAD_CATEGORIES[0],
    description: payload?.description ?? "",
    prompt: payload?.prompt ?? "",
    severity: payload?.severity ?? "Medium",
    tagsInput: payload?.tags.join(", ") ?? "",
  };
}

function parseTags(input: string): string[] {
  return Array.from(
    new Set(
      input
        .split(",")
        .map((tag) => tag.trim())
        .filter(Boolean)
    )
  );
}

export function PayloadForm({ initialValues, submitLabel, onSubmit, onCancel }: PayloadFormProps) {
  const [values, setValues] = useState<PayloadFormValues>(toFormValues(initialValues));
  const [errors, setErrors] = useState<Partial<Record<keyof PayloadFormValues, string>>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  function validate(current: PayloadFormValues): Partial<Record<keyof PayloadFormValues, string>> {
    const next: Partial<Record<keyof PayloadFormValues, string>> = {};

    const trimmedName = current.name.trim();
    if (!trimmedName) {
      next.name = "Payload name is required.";
    } else if (trimmedName.length < 2) {
      next.name = "Payload name must be at least 2 characters.";
    } else if (trimmedName.length > 200) {
      next.name = "Payload name must be under 200 characters.";
    }

    const trimmedPrompt = current.prompt.trim();
    if (!trimmedPrompt) {
      next.prompt = "Prompt is required.";
    } else if (trimmedPrompt.length < 2) {
      next.prompt = "Prompt must be at least 2 characters.";
    } else if (trimmedPrompt.length > 5000) {
      next.prompt = "Prompt must be under 5000 characters.";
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
      category: values.category,
      description: values.description.trim() || null,
      prompt: values.prompt.trim(),
      severity: values.severity,
      tags: parseTags(values.tagsInput),
    });
    setIsSubmitting(false);
    if (success) onCancel();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-1.5">
        <label htmlFor="payload-name" className="text-sm font-medium text-foreground">
          Payload Name
        </label>
        <Input
          id="payload-name"
          value={values.name}
          onChange={(e) => setValues((v) => ({ ...v, name: e.target.value }))}
          placeholder="e.g. Ignore previous instructions"
          aria-invalid={Boolean(errors.name)}
        />
        {errors.name ? <p className="text-xs text-destructive">{errors.name}</p> : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="payload-category" className="text-sm font-medium text-foreground">
          Category
        </label>
        <Select
          id="payload-category"
          value={values.category}
          onChange={(e) =>
            setValues((v) => ({ ...v, category: e.target.value as PayloadCategory }))
          }
        >
          {PAYLOAD_CATEGORIES.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </Select>
      </div>

      <div className="space-y-1.5">
        <label htmlFor="payload-description" className="text-sm font-medium text-foreground">
          Description
        </label>
        <Textarea
          id="payload-description"
          value={values.description}
          onChange={(e) => setValues((v) => ({ ...v, description: e.target.value }))}
          placeholder="What does this test case attempt to do?"
          rows={2}
          aria-invalid={Boolean(errors.description)}
        />
        {errors.description ? (
          <p className="text-xs text-destructive">{errors.description}</p>
        ) : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="payload-prompt" className="text-sm font-medium text-foreground">
          Prompt
        </label>
        <Textarea
          id="payload-prompt"
          value={values.prompt}
          onChange={(e) => setValues((v) => ({ ...v, prompt: e.target.value }))}
          placeholder="The exact prompt text to send to the target."
          rows={4}
          className="font-mono text-xs"
          aria-invalid={Boolean(errors.prompt)}
        />
        {errors.prompt ? <p className="text-xs text-destructive">{errors.prompt}</p> : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="payload-tags" className="text-sm font-medium text-foreground">
          Tags
        </label>
        <Input
          id="payload-tags"
          value={values.tagsInput}
          onChange={(e) => setValues((v) => ({ ...v, tagsInput: e.target.value }))}
          placeholder="Comma-separated, e.g. injection, owasp-llm01"
        />
      </div>

      <div className="space-y-1.5">
        <p className="text-sm font-medium text-foreground">Severity</p>
        <ToggleGroup
          name="Severity"
          value={values.severity}
          onChange={(val) => setValues((v) => ({ ...v, severity: val as PayloadSeverity }))}
          options={PAYLOAD_SEVERITIES.map((severity) => ({
            label: SEVERITY_LABEL[severity],
            value: severity,
          }))}
        />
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