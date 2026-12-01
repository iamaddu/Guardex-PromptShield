import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { ToggleGroup } from "@/components/ui/toggle-group";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { SEVERITY_BADGE_VARIANT, SEVERITY_LABEL } from "@/features/payload-library/constants";
import { ASSESSMENT_STATUSES, STATUS_LABEL } from "@/features/assessments/constants";
import { useAssessmentFormOptions } from "@/features/assessments/hooks/useAssessmentFormOptions";
import { useScanProfiles } from "@/features/scan-profiles/hooks/useScanProfiles";
import { fetchScanProfilePayloads } from "@/features/scan-profiles/api/scanProfilesApi";
import { ApiError } from "@/lib/api/client";
import type { ScanProfileKey } from "@/features/scan-profiles/types";
import type {
  Assessment,
  AssessmentCreateInput,
  AssessmentStatus,
} from "@/features/assessments/types";

export interface AssessmentFormValues {
  name: string;
  target_id: string;
  payload_ids: string[];
  use_context_aware_payloads: boolean;
  status: AssessmentStatus;
  risk_score: string;
  findings_count: string;
}

interface AssessmentFormProps {
  initialValues?: Assessment;
  submitLabel: string;
  onSubmit: (values: AssessmentCreateInput) => Promise<boolean>;
  onCancel: () => void;
}

function toFormValues(assessment?: Assessment): AssessmentFormValues {
  return {
    name: assessment?.name ?? "",
    target_id: assessment?.target_id ?? "",
    payload_ids: assessment?.payload_ids ?? [],
    use_context_aware_payloads: assessment?.use_context_aware_payloads ?? false,
    status: assessment?.status ?? "queued",
    risk_score: assessment?.risk_score != null ? String(assessment.risk_score) : "",
    findings_count: assessment?.findings_count != null ? String(assessment.findings_count) : "0",
  };
}

export function AssessmentForm({
  initialValues,
  submitLabel,
  onSubmit,
  onCancel,
}: AssessmentFormProps) {
  const [values, setValues] = useState<AssessmentFormValues>(toFormValues(initialValues));
  const [errors, setErrors] = useState<Partial<Record<keyof AssessmentFormValues, string>>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { targets, payloads, isLoading, error } = useAssessmentFormOptions(true);
  const { profiles, isLoading: isLoadingProfiles } = useScanProfiles();
  const [scanProfile, setScanProfile] = useState<ScanProfileKey>("custom");
  const [isApplyingProfile, setIsApplyingProfile] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);

  // Recommended Categories: auto-loaded from the selected target's
  // Target Analysis result (see AnalyzeTargetDialog / target_analysis_service).
  // Purely a convenience pre-check -- the analyst can enable, disable,
  // or fully replace the payload selection below at any time, and this
  // never applies at all when editing an existing assessment (only
  // when picking a target while creating a new one), so nothing about
  // editing an existing assessment changes.
  const [checkedCategories, setCheckedCategories] = useState<string[]>([]);
  const selectedTarget = targets.find((t) => t.id === values.target_id);

  useEffect(() => {
    if (initialValues) return; // never auto-apply when editing an existing assessment
    if (!values.target_id) {
      setCheckedCategories([]);
      return;
    }
    const target = targets.find((t) => t.id === values.target_id);
    const recommended = target?.recommended_categories ?? [];
    setCheckedCategories(recommended);
    if (recommended.length > 0) {
      const matchingIds = payloads
        .filter((p) => p.categories.some((c) => recommended.includes(c)))
        .map((p) => p.id);
      setValues((v) => ({ ...v, payload_ids: matchingIds }));
      setScanProfile("custom");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [values.target_id]);

  function toggleCategory(category: string) {
    const next = checkedCategories.includes(category)
      ? checkedCategories.filter((c) => c !== category)
      : [...checkedCategories, category];
    setCheckedCategories(next);
    const matchingIds = payloads.filter((p) => p.categories.some((c) => next.includes(c))).map((p) => p.id);
    setValues((v) => ({ ...v, payload_ids: matchingIds }));
    setScanProfile("custom");
  }

  async function handleScanProfileChange(key: ScanProfileKey) {
    setScanProfile(key);
    setProfileError(null);
    if (key === "custom") return;

    setIsApplyingProfile(true);
    try {
      const { items } = await fetchScanProfilePayloads(key);
      setValues((v) => ({ ...v, payload_ids: items.map((p) => p.id) }));
    } catch (err) {
      setProfileError(
        err instanceof ApiError ? err.message : "Could not load payloads for that scan profile."
      );
    } finally {
      setIsApplyingProfile(false);
    }
  }

  function toggleFilter(payloadId: string) {
    setValues((v) => ({
      ...v,
      payload_ids: v.payload_ids.includes(payloadId)
        ? v.payload_ids.filter((id) => id !== payloadId)
        : [...v.payload_ids, payloadId],
    }));
    // Manually adjusting the checklist after a profile pre-checked it means
    // the selection is no longer exactly that profile's match set --
    // revert the picker to "Custom" so it doesn't misrepresent what's selected.
    setScanProfile("custom");
  }

  function validate(current: AssessmentFormValues): Partial<Record<keyof AssessmentFormValues, string>> {
    const next: Partial<Record<keyof AssessmentFormValues, string>> = {};

    const trimmedName = current.name.trim();
    if (!trimmedName) {
      next.name = "Assessment name is required.";
    } else if (trimmedName.length < 2) {
      next.name = "Assessment name must be at least 2 characters.";
    } else if (trimmedName.length > 200) {
      next.name = "Assessment name must be under 200 characters.";
    }

    if (!current.target_id) {
      next.target_id = "Select a target.";
    }

    if (current.payload_ids.length === 0) {
      next.payload_ids = "Select at least one payload.";
    }

    if (current.risk_score.trim() !== "") {
      const score = Number(current.risk_score);
      if (Number.isNaN(score) || score < 0 || score > 100) {
        next.risk_score = "Risk score must be a number between 0 and 100.";
      }
    }

    if (current.findings_count.trim() !== "") {
      const count = Number(current.findings_count);
      if (Number.isNaN(count) || count < 0 || !Number.isInteger(count)) {
        next.findings_count = "Findings count must be a whole number of 0 or more.";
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
      target_id: values.target_id,
      scan_profile: scanProfile === "custom" ? null : scanProfile,
      payload_ids: values.payload_ids,
      use_context_aware_payloads: values.use_context_aware_payloads,
      status: values.status,
      risk_score: values.risk_score.trim() === "" ? null : Number(values.risk_score),
      findings_count: values.findings_count.trim() === "" ? 0 : Number(values.findings_count),
    });
    setIsSubmitting(false);
    if (success) onCancel();
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-full" />
        <Skeleton className="h-9 w-full" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (error) {
    return <p className="text-sm text-destructive">{error}</p>;
  }

  if (targets.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No targets are registered yet. Add a target on the Targets page before creating an
        assessment.
      </p>
    );
  }

  if (payloads.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        The payload library is empty. Add a payload before creating an assessment.
      </p>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-1.5">
        <label htmlFor="assessment-name" className="text-sm font-medium text-foreground">
          Assessment Name
        </label>
        <Input
          id="assessment-name"
          value={values.name}
          onChange={(e) => setValues((v) => ({ ...v, name: e.target.value }))}
          placeholder="e.g. Support Bot — Full Sweep"
          aria-invalid={Boolean(errors.name)}
        />
        {errors.name ? <p className="text-xs text-destructive">{errors.name}</p> : null}
      </div>

      <div className="space-y-1.5">
        <label htmlFor="assessment-target" className="text-sm font-medium text-foreground">
          Target
        </label>
        <Select
          id="assessment-target"
          value={values.target_id}
          onChange={(e) => setValues((v) => ({ ...v, target_id: e.target.value }))}
          aria-invalid={Boolean(errors.target_id)}
        >
          <option value="">Select a target…</option>
          {targets.map((target) => (
            <option key={target.id} value={target.id}>
              {target.name}
            </option>
          ))}
        </Select>
        {errors.target_id ? <p className="text-xs text-destructive">{errors.target_id}</p> : null}
      </div>

      {selectedTarget && (selectedTarget.recommended_categories ?? []).length > 0 ? (
        <div className="space-y-1.5 rounded-md border border-border bg-white/[0.02] p-3">
          <p className="text-sm font-medium text-foreground">Recommended Categories</p>
          <p className="text-xs text-muted-foreground">
            From Target Analysis of "{selectedTarget.name}" — pre-checked below. Enable, disable,
            or ignore these; the payload checklist stays fully editable either way.
          </p>
          <div className="flex flex-wrap gap-x-4 gap-y-2 pt-1">
            {(selectedTarget.recommended_categories ?? []).map((category) => (
              <label key={category} className="flex cursor-pointer items-center gap-2 text-sm text-foreground">
                <input
                  type="checkbox"
                  checked={checkedCategories.includes(category)}
                  onChange={() => toggleCategory(category)}
                  className="size-4 shrink-0 rounded border-input bg-surface accent-primary"
                />
                {category}
              </label>
            ))}
          </div>
        </div>
      ) : null}

      <div className="space-y-1.5">
        <label htmlFor="assessment-scan-profile" className="text-sm font-medium text-foreground">
          Scan Profile
        </label>
        <Select
          id="assessment-scan-profile"
          value={scanProfile}
          onChange={(e) => handleScanProfileChange(e.target.value as ScanProfileKey)}
          disabled={isLoadingProfiles || isApplyingProfile}
        >
          {profiles.map((profile) => (
            <option key={profile.key} value={profile.key} disabled={profile.key !== "custom" && profile.payload_count === 0}>
              {profile.label} ({profile.key === "custom" ? "manual" : `${profile.payload_count} payload${profile.payload_count === 1 ? "" : "s"}`})
            </option>
          ))}
        </Select>
        <p className="text-xs text-muted-foreground">
          {scanProfile === "custom"
            ? "Manually choose payloads below, or pick a profile to pre-check its matching payloads."
            : isApplyingProfile
              ? "Applying profile…"
              : "Payloads below were pre-checked from this profile — edit the checklist freely."}
        </p>
        {profileError ? <p className="text-xs text-destructive">{profileError}</p> : null}
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <p className="text-sm font-medium text-foreground">Payloads</p>
          <span className="text-xs text-muted-foreground">
            {values.payload_ids.length} selected
          </span>
        </div>
        <ScrollArea className="h-48 rounded-md border border-border">
          <div className="divide-y divide-border">
            {payloads.map((payload) => {
              const checked = values.payload_ids.includes(payload.id);
              return (
                <label
                  key={payload.id}
                  className="flex cursor-pointer items-start gap-3 px-3 py-2.5 hover:bg-white/5"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => toggleFilter(payload.id)}
                    className="mt-0.5 size-4 shrink-0 rounded border-input bg-surface accent-primary"
                  />
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center justify-between gap-2">
                      <span className="truncate text-sm text-foreground">{payload.name}</span>
                      <Badge variant={SEVERITY_BADGE_VARIANT[payload.severity]}>
                        {SEVERITY_LABEL[payload.severity]}
                      </Badge>
                    </span>
                    <span className="text-xs text-muted-foreground">{payload.category}</span>
                  </span>
                </label>
              );
            })}
          </div>
        </ScrollArea>
        {errors.payload_ids ? (
          <p className="text-xs text-destructive">{errors.payload_ids}</p>
        ) : null}
      </div>

      <label className="flex cursor-pointer items-start gap-3 rounded-md border border-border p-3">
        <input
          type="checkbox"
          checked={values.use_context_aware_payloads}
          onChange={(e) => setValues((v) => ({ ...v, use_context_aware_payloads: e.target.checked }))}
          className="mt-0.5 size-4 shrink-0 rounded border-input bg-surface accent-primary"
        />
        <span>
          <span className="block text-sm font-medium text-foreground">
            AI Context-Aware Payload Wording
          </span>
          <span className="block text-xs text-muted-foreground">
            Optional. When enabled, each selected payload's wording is rewritten for this
            target's specific context at run time (same attack technique, contextual example) —
            the Payload Library itself is never modified, and the rewritten prompts only exist
            for this assessment's execution.
          </span>
        </span>
      </label>

      <div className="space-y-1.5">
        <p className="text-sm font-medium text-foreground">Status</p>
        <ToggleGroup
          name="Status"
          value={values.status}
          onChange={(val) => setValues((v) => ({ ...v, status: val as AssessmentStatus }))}
          options={ASSESSMENT_STATUSES.map((status) => ({
            label: STATUS_LABEL[status],
            value: status,
          }))}
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-1.5">
          <label htmlFor="assessment-risk-score" className="text-sm font-medium text-foreground">
            Risk Score
          </label>
          <Input
            id="assessment-risk-score"
            type="number"
            min={0}
            max={100}
            value={values.risk_score}
            onChange={(e) => setValues((v) => ({ ...v, risk_score: e.target.value }))}
            placeholder="0-100"
            aria-invalid={Boolean(errors.risk_score)}
          />
          {errors.risk_score ? (
            <p className="text-xs text-destructive">{errors.risk_score}</p>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <label htmlFor="assessment-findings" className="text-sm font-medium text-foreground">
            Findings Count
          </label>
          <Input
            id="assessment-findings"
            type="number"
            min={0}
            value={values.findings_count}
            onChange={(e) => setValues((v) => ({ ...v, findings_count: e.target.value }))}
            aria-invalid={Boolean(errors.findings_count)}
          />
          {errors.findings_count ? (
            <p className="text-xs text-destructive">{errors.findings_count}</p>
          ) : null}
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