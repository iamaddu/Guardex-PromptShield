import { useMemo, useState } from "react";
import { ShieldAlert, AlertTriangle, SearchX } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAssessments } from "@/features/assessments/hooks/useAssessments";
import { AssessmentCard } from "@/features/assessments/components/AssessmentCard";
import { AssessmentFormDialog } from "@/features/assessments/components/AssessmentFormDialog";
import { DeleteAssessmentDialog } from "@/features/assessments/components/DeleteAssessmentDialog";
import {
  AssessmentFilters,
  ALL_STATUSES,
} from "@/features/assessments/components/AssessmentFilters";
import type { Assessment, AssessmentStatus } from "@/features/assessments/types";
import { ExecutionDetailsDialog } from "@/features/execution/components/ExecutionDetailsDialog";
import type { Execution } from "@/features/execution/types";
import { ReportDetailsDialog } from "@/features/reports/components/ReportDetailsDialog";
import * as reportsApi from "@/features/reports/api/reportsApi";
import type { ReportDetail } from "@/features/reports/types";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";

export function AssessmentsPage() {
  const { assessments, isLoading, error, reload, add, edit, remove } = useAssessments();
  const toast = useToast();

  const [isAddOpen, setIsAddOpen] = useState(false);
  const [editingAssessment, setEditingAssessment] = useState<Assessment | undefined>(undefined);
  const [deletingAssessment, setDeletingAssessment] = useState<Assessment | undefined>(undefined);

  const [viewingResults, setViewingResults] = useState<
    { assessment: Assessment; execution: Execution } | undefined
  >(undefined);
  const [viewingReportId, setViewingReportId] = useState<string | null>(null);
  const [reportActionAssessmentId, setReportActionAssessmentId] = useState<string | null>(null);
  const [downloadingReportId, setDownloadingReportId] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<AssessmentStatus | typeof ALL_STATUSES>(ALL_STATUSES);

  const filteredAssessments = useMemo(() => {
    const query = search.trim().toLowerCase();
    return assessments.filter((assessment) => {
      const matchesSearch =
        !query ||
        assessment.name.toLowerCase().includes(query) ||
        assessment.target_name.toLowerCase().includes(query);
      const matchesStatus = status === ALL_STATUSES || assessment.status === status;
      return matchesSearch && matchesStatus;
    });
  }, [assessments, search, status]);

  const hasActiveFilters = Boolean(search.trim()) || status !== ALL_STATUSES;

  function handleViewResults(assessment: Assessment, execution: Execution) {
    setViewingResults({ assessment, execution });
  }

  async function handleViewReport(assessment: Assessment) {
    setReportActionAssessmentId(assessment.id);
    try {
      const report = await reportsApi.generateReport(assessment.id);
      setViewingReportId(report.id);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not prepare the report.");
    } finally {
      setReportActionAssessmentId(null);
    }
  }

  async function handleDownloadReport(assessment: Assessment) {
    setReportActionAssessmentId(assessment.id);
    try {
      const report = await reportsApi.generateReport(assessment.id);
      setDownloadingReportId(report.id);
      await reportsApi.downloadReportPdf(report.id, `promptshield-report-${assessment.name}`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not download the report.");
    } finally {
      setReportActionAssessmentId(null);
      setDownloadingReportId(null);
    }
  }

  async function handleDownloadViewedReport(report: ReportDetail) {
    setDownloadingReportId(report.id);
    try {
      await reportsApi.downloadReportPdf(report.id, `promptshield-report-${report.assessment_name}`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not download the report.");
    } finally {
      setDownloadingReportId(null);
    }
  }

  return (
    <>
      <PageHeader
        title="Security Assessments"
        description="Run and review LLM security assessments against the OWASP LLM Top 10."
        actions={
          <Button size="sm" onClick={() => setIsAddOpen(true)}>
            New Assessment
          </Button>
        }
      />

      {!isLoading && !error && assessments.length > 0 ? (
        <AssessmentFilters
          search={search}
          onSearchChange={setSearch}
          status={status}
          onStatusChange={setStatus}
        />
      ) : null}

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Card key={i}>
              <CardContent className="space-y-4 p-6">
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-16 w-full" />
                <Skeleton className="h-8 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load assessments" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={reload}>
              Retry
            </Button>
          </div>
        </div>
      ) : assessments.length === 0 ? (
        <EmptyState
          icon={ShieldAlert}
          title="No assessments yet"
          description="Pair a target with one or more payloads to configure your first assessment."
        />
      ) : filteredAssessments.length === 0 ? (
        <EmptyState
          icon={SearchX}
          title="No assessments match your filters"
          description={
            hasActiveFilters
              ? "Try a different search term or status."
              : "Try adjusting your search or filters."
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filteredAssessments.map((assessment, i) => (
            <AssessmentCard
              key={assessment.id}
              assessment={assessment}
              index={i}
              onEdit={setEditingAssessment}
              onDelete={setDeletingAssessment}
              onRunSettled={reload}
              onViewResults={handleViewResults}
              onViewReport={handleViewReport}
              onDownloadReport={handleDownloadReport}
              reportActionAssessmentId={reportActionAssessmentId}
            />
          ))}
        </div>
      )}

      <AssessmentFormDialog open={isAddOpen} onClose={() => setIsAddOpen(false)} onSubmit={add} />

      <AssessmentFormDialog
        open={Boolean(editingAssessment)}
        onClose={() => setEditingAssessment(undefined)}
        assessment={editingAssessment}
        onSubmit={(values) => {
          if (!editingAssessment) return Promise.resolve(false);
          return edit(editingAssessment.id, values);
        }}
      />

      <DeleteAssessmentDialog
        open={Boolean(deletingAssessment)}
        onClose={() => setDeletingAssessment(undefined)}
        assessment={deletingAssessment}
        onConfirm={remove}
      />

      <ExecutionDetailsDialog
        open={Boolean(viewingResults)}
        onClose={() => setViewingResults(undefined)}
        assessment={viewingResults?.assessment}
        execution={viewingResults?.execution}
      />

      <ReportDetailsDialog
        reportId={viewingReportId}
        onClose={() => setViewingReportId(null)}
        onDownload={handleDownloadViewedReport}
        isDownloading={viewingReportId === downloadingReportId}
      />
    </>
  );
}