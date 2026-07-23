import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, Download, Eye, ListChecks, PlayCircle, Trash2 } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as executionsApi from "@/features/execution/api/executionsApi";
import * as assessmentsApi from "@/features/assessments/api/assessmentsApi";
import { ExecutionProgress } from "@/features/execution/components/ExecutionProgress";
import { ExecutionDetailsDialog } from "@/features/execution/components/ExecutionDetailsDialog";
import { DeleteExecutionDialog } from "@/features/execution/components/DeleteExecutionDialog";
import type { Execution, ExecutionStatus, ExecutionSummary } from "@/features/execution/types";
import type { Assessment } from "@/features/assessments/types";

const POLL_INTERVAL_MS = 2000;

function isActiveStatus(status: ExecutionStatus): boolean {
  return status === "Queued" || status === "Running";
}

function formatTimestamp(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

/**
 * Standalone Executions page.
 *
 * Lists every execution that has ever been started (across all
 * assessments), shows its live status/progress, and lets you open
 * the existing `ExecutionDetailsDialog` for the full per-payload
 * results. Reuses `executionsApi` / `assessmentsApi` and the existing
 * `ExecutionProgress` / `ExecutionDetailsDialog` components as-is —
 * no changes to the `execution` feature itself.
 */
export function ExecutionsPage() {
  const [executions, setExecutions] = useState<ExecutionSummary[]>([]);
  const [assessmentsById, setAssessmentsById] = useState<Record<string, Assessment>>({});
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [loadingDetailsId, setLoadingDetailsId] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [deletingExecution, setDeletingExecution] = useState<ExecutionSummary | undefined>(undefined);
  const [viewingResults, setViewingResults] = useState<{ assessment: Assessment; execution: Execution } | undefined>(undefined);
  const toast = useToast();

  const load = useCallback(async (isBackgroundRefresh = false) => {
    if (!isBackgroundRefresh) setIsLoading(true);
    try {
      const [executionsRes, assessmentsRes] = await Promise.all([
        executionsApi.fetchExecutions(),
        assessmentsApi.fetchAssessments(),
      ]);
      setExecutions(executionsRes.items);
      setAssessmentsById(Object.fromEntries(assessmentsRes.items.map((a) => [a.id, a])));
      setError(null);
    } catch (err) {
      setError(messageFor(err, "Could not load executions."));
    } finally {
      if (!isBackgroundRefresh) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Poll while at least one execution is still Queued/Running, so
  // progress bars update live without a manual refresh.
  useEffect(() => {
    if (!executions.some((execution) => isActiveStatus(execution.status))) return;
    const interval = window.setInterval(() => load(true), POLL_INTERVAL_MS);
    return () => window.clearInterval(interval);
  }, [executions, load]);

  const sortedExecutions = useMemo(
    () =>
      [...executions].sort((a, b) => {
        const aTime = a.started_at ? new Date(a.started_at).getTime() : 0;
        const bTime = b.started_at ? new Date(b.started_at).getTime() : 0;
        return bTime - aTime;
      }),
    [executions]
  );

  async function handleViewDetails(summary: ExecutionSummary) {
    const assessment = assessmentsById[summary.assessment_id];
    if (!assessment) {
      toast.error("Could not find the assessment for this execution.");
      return;
    }
    setLoadingDetailsId(summary.id);
    try {
      const execution = await executionsApi.fetchExecution(summary.id);
      setViewingResults({ assessment, execution });
    } catch (err) {
      toast.error(messageFor(err, "Could not load execution details."));
    } finally {
      setLoadingDetailsId(null);
    }
  }

  async function handleDownloadJson(summary: ExecutionSummary) {
    setDownloadingId(summary.id);
    try {
      const execution = await executionsApi.fetchExecution(summary.id);
      await executionsApi.downloadExecutionJson(
        execution,
        `promptshield-execution-${summary.id}`
      );
    } catch (err) {
      toast.error(messageFor(err, "Could not download execution JSON."));
    } finally {
      setDownloadingId(null);
    }
  }

  async function handleDeleteExecution(summary: ExecutionSummary) {
    try {
      await executionsApi.deleteExecution(summary.id);
      setExecutions((current) => current.filter((execution) => execution.id !== summary.id));
      if (viewingResults?.execution.id === summary.id) setViewingResults(undefined);
      toast.success("Execution deleted.");
      return true;
    } catch (err) {
      toast.error(messageFor(err, "Could not delete the execution."));
      return false;
    }
  }

  return (
    <>
      <PageHeader
        title="Executions"
        description="Live status and results for every assessment run."
      />

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Card key={i}>
              <CardContent className="space-y-4 p-6">
                <Skeleton className="h-4 w-2/3" />
                <Skeleton className="h-2 w-full" />
                <Skeleton className="h-8 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load executions" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={() => load()}>
              Retry
            </Button>
          </div>
        </div>
      ) : sortedExecutions.length === 0 ? (
        <EmptyState
          icon={PlayCircle}
          title="No executions yet"
          description="Run a Security Assessment to see live execution status and results here."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {sortedExecutions.map((execution) => {
            const assessment = assessmentsById[execution.assessment_id];
            return (
              <Card key={execution.id}>
                <CardContent className="space-y-4 p-6">
                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5 text-sm font-medium text-foreground">
                      <ListChecks className="size-3.5 shrink-0 text-muted-foreground" />
                      <span className="truncate">{assessment?.name ?? "Unknown assessment"}</span>
                    </div>
                    {assessment ? (
                      <p className="truncate text-xs text-muted-foreground">
                        Target: {assessment.target_name}
                      </p>
                    ) : null}
                  </div>

                  <ExecutionProgress status={execution.status} progress={execution.progress} />

                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span>
                      {execution.completed_payloads} / {execution.total_payloads} payloads
                    </span>
                    <span>{formatTimestamp(execution.started_at)}</span>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      className="flex-1"
                      disabled={!assessment || loadingDetailsId === execution.id}
                      onClick={() => handleViewDetails(execution)}
                    >
                      <Eye className="size-4" />
                      {loadingDetailsId === execution.id ? "Loading…" : "View Details"}
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="flex-1"
                      disabled={downloadingId === execution.id}
                      onClick={() => handleDownloadJson(execution)}
                    >
                      <Download className="size-4" />
                      {downloadingId === execution.id ? "Downloading…" : "Download JSON"}
                    </Button>
                    <Button
                      size="icon"
                      variant="ghost"
                      aria-label={`Delete execution ${execution.id}`}
                      onClick={() => setDeletingExecution(execution)}
                    >
                      <Trash2 className="size-4 text-destructive" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <ExecutionDetailsDialog
        open={Boolean(viewingResults)}
        onClose={() => setViewingResults(undefined)}
        assessment={viewingResults?.assessment}
        execution={viewingResults?.execution}
      />

      <DeleteExecutionDialog
        open={Boolean(deletingExecution)}
        onClose={() => setDeletingExecution(undefined)}
        execution={deletingExecution}
        onConfirm={handleDeleteExecution}
      />
    </>
  );
}