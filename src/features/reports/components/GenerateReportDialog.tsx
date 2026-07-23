import { useEffect, useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { fetchAssessments } from "@/features/assessments/api/assessmentsApi";
import type { Assessment } from "@/features/assessments/types";

export interface GenerateReportDialogProps {
  open: boolean;
  onClose: () => void;
  onGenerate: (assessmentId: string, assessmentName: string) => Promise<boolean>;
  isGenerating: boolean;
}

/**
 * Reuses the existing Assessments API directly (`fetchAssessments`)
 * rather than duplicating fetch logic — mirrors
 * `useAssessmentFormOptions`'s "reuse the other feature's API module"
 * pattern. Only assessments with at least one completed run make
 * sense to report on, so the picker filters to `status === "completed"`.
 */
export function GenerateReportDialog({
  open,
  onClose,
  onGenerate,
  isGenerating,
}: GenerateReportDialogProps) {
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    setIsLoading(true);
    fetchAssessments()
      .then(({ items }) => {
        if (cancelled) return;
        const completed = items.filter((a) => a.status === "completed");
        setAssessments(completed);
        setSelectedId(completed[0]?.id ?? "");
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [open]);

  const selected = assessments.find((a) => a.id === selectedId);

  const handleGenerate = async () => {
    if (!selected) return;
    const success = await onGenerate(selected.id, selected.name);
    if (success) onClose();
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Generate Report"
      description="Snapshots a completed assessment's target, results, findings, and risk score into a downloadable report."
    >
      <div className="space-y-4 p-5">
        {isLoading ? (
          <p className="text-sm text-muted-foreground">Loading completed assessments…</p>
        ) : assessments.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No completed assessments yet. Run an assessment to completion before generating a report.
          </p>
        ) : (
          <div className="space-y-2">
            <label className="text-sm font-medium text-foreground" htmlFor="report-assessment-select">
              Assessment
            </label>
            <Select
              id="report-assessment-select"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
            >
              {assessments.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name} — {a.target_name}
                </option>
              ))}
            </Select>
          </div>
        )}

        <div className="flex justify-end gap-2 pt-2">
          <Button size="sm" variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button size="sm" onClick={handleGenerate} disabled={!selected || isGenerating}>
            {isGenerating ? "Generating…" : "Generate Report"}
          </Button>
        </div>
      </div>
    </Dialog>
  );
}