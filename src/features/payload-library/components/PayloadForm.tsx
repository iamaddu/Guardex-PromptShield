import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup } from "@/components/ui/toggle-group";
import { cn } from "@/lib/utils";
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
  categories: PayloadCategory[];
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
    categories: payload?.categories ?? [PAYLOAD_CATEGORIES[0]],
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

/**
 * Multi-select chip grid for categories. There is no existing multi-select
 * primitive in `components/ui` (only the single-choice `ToggleGroup`), so
 * this is a lightweight, locally-scoped variant that keeps the same visual
 * language (segmented, pill-style buttons) but toggles membership in a list
 * instead of picking one exclusive value.
 */
function CategoryMultiSelect({
  value,
  onChange,
  error,
}: {
  value: PayloadCategory[];
  onChange: (value: PayloadCategory[]) => void;
  error?: string;
}) {
  function toggle(category: PayloadCategory) {
    if (value.includes(category)) {
      onChange(value.filter((c) => c !== category));
    } else {
      onChange([...value, category]);
    }
  }

  return (
    <div className="space-y-1.5">
      <label className="text-sm font-medium text-foreground">Categories</label>
      <div
        role="group"
        aria-label="Categories"
        className="flex flex-wrap gap-1.5 rounded-md border border-border bg-surface p-2"
      >
        {PAYLOAD_CATEGORIES.map((category) => {
          const isActive = value.includes(category);
          return (
            <button
              key={category}
              type="button"
              aria-pressed={isActive}
              onClick={() => toggle(category)}
              className={cn(
                "rounded-sm px-3 py-1.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary/15 text-primary"
                  : "text-muted-foreground hover:bg-white/5 hover:text-foreground"
              )}
            >
              {category}
            </button>
          );
        })}
      </div>
      <p className="text-xs text-muted-foreground">Select at least one category.</p>
      {error ? <p className="text-xs text-destructive">{error}</p> : null}
    </div>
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

    if (current.categories.length === 0) {
      next.categories = "Select at least one category.";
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
      categories: values.categories,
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

      <CategoryMultiSelect
        value={values.categories}
        onChange={(categories) => setValues((v) => ({ ...v, categories }))}
        error={errors.categories}
      />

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