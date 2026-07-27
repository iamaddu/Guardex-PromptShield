import { useState, type FormEvent } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup } from "@/components/ui/toggle-group";
import { cn } from "@/lib/utils";
import {
  PAYLOAD_CATEGORIES,
  PAYLOAD_SEVERITIES,
  PAYLOAD_STATUSES,
  SEVERITY_LABEL,
  STATUS_LABEL,
} from "@/features/payload-library/constants";
import type {
  Payload,
  PayloadCategory,
  PayloadCreateInput,
  PayloadSeverity,
  PayloadStatus,
} from "@/features/payload-library/types";

export interface PayloadFormValues {
  name: string;
  categories: PayloadCategory[];
  description: string;
  prompt: string;
  severity: PayloadSeverity;
  tagsInput: string;
  status: PayloadStatus;
  riskScoreInput: string;
  owaspMapping: string;
  source: string;
  author: string;
  notes: string;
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
    status: payload?.status ?? "active",
    riskScoreInput: payload?.risk_score != null ? String(payload.risk_score) : "",
    owaspMapping: payload?.owasp_mapping ?? "",
    source: payload?.source ?? "Manual",
    author: payload?.author ?? "",
    notes: payload?.notes ?? "",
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
  const [isMetadataOpen, setIsMetadataOpen] = useState(
    () =>
      Boolean(
        initialValues?.risk_score != null ||
          initialValues?.owasp_mapping ||
          initialValues?.author ||
          initialValues?.notes ||
          (initialValues?.source && initialValues.source !== "Manual") ||
          (initialValues && initialValues.status !== "active")
      )
  );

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

    if (current.riskScoreInput.trim()) {
      const parsed = Number(current.riskScoreInput.trim());
      if (!Number.isInteger(parsed) || parsed < 0 || parsed > 100) {
        next.riskScoreInput = "Risk score must be a whole number between 0 and 100.";
      }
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
      status: values.status,
      risk_score: values.riskScoreInput.trim() ? Number(values.riskScoreInput.trim()) : null,
      owasp_mapping: values.owaspMapping.trim() || null,
      source: values.source.trim() || null,
      author: values.author.trim() || null,
      notes: values.notes.trim() || null,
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

      <div className="space-y-2 border-t border-border pt-3">
        <button
          type="button"
          onClick={() => setIsMetadataOpen((open) => !open)}
          className="flex items-center gap-1.5 text-sm font-medium text-foreground"
          aria-expanded={isMetadataOpen}
        >
          {isMetadataOpen ? (
            <ChevronDown className="h-4 w-4 text-muted-foreground" />
          ) : (
            <ChevronRight className="h-4 w-4 text-muted-foreground" />
          )}
          Additional Metadata
        </button>

        {isMetadataOpen ? (
          <div className="space-y-4 pl-0.5 pt-1">
            <div className="space-y-1.5">
              <p className="text-sm font-medium text-foreground">Status</p>
              <ToggleGroup
                name="Status"
                value={values.status}
                onChange={(val) => setValues((v) => ({ ...v, status: val as PayloadStatus }))}
                options={PAYLOAD_STATUSES.map((status) => ({
                  label: STATUS_LABEL[status],
                  value: status,
                }))}
              />
              <p className="text-xs text-muted-foreground">
                Only Active payloads are matched by built-in Scan Profiles.
              </p>
            </div>

            <div className="flex flex-col gap-4 sm:flex-row">
              <div className="flex-1 space-y-1.5">
                <label htmlFor="payload-risk-score" className="text-sm font-medium text-foreground">
                  Risk Score
                </label>
                <Input
                  id="payload-risk-score"
                  inputMode="numeric"
                  value={values.riskScoreInput}
                  onChange={(e) => setValues((v) => ({ ...v, riskScoreInput: e.target.value }))}
                  placeholder="0-100"
                  aria-invalid={Boolean(errors.riskScoreInput)}
                />
                {errors.riskScoreInput ? (
                  <p className="text-xs text-destructive">{errors.riskScoreInput}</p>
                ) : null}
              </div>

              <div className="flex-1 space-y-1.5">
                <label htmlFor="payload-owasp-mapping" className="text-sm font-medium text-foreground">
                  OWASP Mapping
                </label>
                <Input
                  id="payload-owasp-mapping"
                  value={values.owaspMapping}
                  onChange={(e) => setValues((v) => ({ ...v, owaspMapping: e.target.value }))}
                  placeholder="e.g. LLM01"
                />
              </div>
            </div>

            <div className="flex flex-col gap-4 sm:flex-row">
              <div className="flex-1 space-y-1.5">
                <label htmlFor="payload-source" className="text-sm font-medium text-foreground">
                  Source
                </label>
                <Input
                  id="payload-source"
                  value={values.source}
                  onChange={(e) => setValues((v) => ({ ...v, source: e.target.value }))}
                  placeholder="e.g. Manual, OWASP"
                />
              </div>

              <div className="flex-1 space-y-1.5">
                <label htmlFor="payload-author" className="text-sm font-medium text-foreground">
                  Author
                </label>
                <Input
                  id="payload-author"
                  value={values.author}
                  onChange={(e) => setValues((v) => ({ ...v, author: e.target.value }))}
                  placeholder="Who added this payload?"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="payload-notes" className="text-sm font-medium text-foreground">
                Notes
              </label>
              <Textarea
                id="payload-notes"
                value={values.notes}
                onChange={(e) => setValues((v) => ({ ...v, notes: e.target.value }))}
                placeholder="Any additional context for this payload."
                rows={2}
              />
            </div>

            {initialValues ? (
              <p className="text-xs text-muted-foreground">Version {initialValues.version}</p>
            ) : null}
          </div>
        ) : null}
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