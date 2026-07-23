import { useState } from "react";
import { FileText, Plus } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useReports } from "@/features/reports/hooks/useReports";
import { GenerateReportDialog } from "@/features/reports/components/GenerateReportDialog";
import { ReportCard } from "@/features/reports/components/ReportCard";
import { ReportDetailsDialog } from "@/features/reports/components/ReportDetailsDialog";
import { DeleteReportDialog } from "@/features/reports/components/DeleteReportDialog";
import * as reportsApi from "@/features/reports/api/reportsApi";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import type { ReportListItem, ReportDetail } from "@/features/reports/types";

export function ReportsPage() {
  const {
    reports,
    isLoading,
    error,
    generate,
    generatingAssessmentId,
    download,
    downloadingId,
    remove,
  } = useReports();
  const [isGenerateOpen, setIsGenerateOpen] = useState(false);
  const [viewingReportId, setViewingReportId] = useState<string | null>(null);
  const [deletingReport, setDeletingReport] = useState<ReportListItem | undefined>(undefined);
  const toast = useToast();

  const handleGenerate = async (assessmentId: string, assessmentName: string) => {
    return generate(assessmentId, assessmentName);
  };

  const handleDownloadFromCard = (report: ReportListItem) => {
    download(report.id, report.assessment_name);
  };

  const handleDownloadFromDialog = async (report: ReportDetail) => {
    try {
      await reportsApi.downloadReportPdf(report.id, `promptshield-report-${report.assessment_name}`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not download the report.");
    }
  };

  return (
    <>
      <PageHeader
        title="Reports"
        description="Generate and export findings for stakeholders and compliance."
        actions={
          <Button size="sm" onClick={() => setIsGenerateOpen(true)}>
            <Plus className="mr-1.5 size-4" />
            Generate Report
          </Button>
        }
      />

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-56 w-full rounded-lg" />
          ))}
        </div>
      ) : error ? (
        <EmptyState icon={FileText} title="Could not load reports" description={error} />
      ) : reports.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No reports generated"
          description="Completed assessments can be compiled into shareable reports here."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {reports.map((report) => (
            <ReportCard
              key={report.id}
              report={report}
              onView={(r) => setViewingReportId(r.id)}
              onDownload={handleDownloadFromCard}
              onDelete={setDeletingReport}
              isDownloading={downloadingId === report.id}
            />
          ))}
        </div>
      )}

      <GenerateReportDialog
        open={isGenerateOpen}
        onClose={() => setIsGenerateOpen(false)}
        onGenerate={handleGenerate}
        isGenerating={generatingAssessmentId !== null}
      />

      <ReportDetailsDialog
        reportId={viewingReportId}
        onClose={() => setViewingReportId(null)}
        onDownload={handleDownloadFromDialog}
        isDownloading={viewingReportId === downloadingId}
      />

      <DeleteReportDialog
        open={Boolean(deletingReport)}
        onClose={() => setDeletingReport(undefined)}
        report={deletingReport}
        onConfirm={(report) => remove(report.id, report.assessment_name)}
      />
    </>
  );
}