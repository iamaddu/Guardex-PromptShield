import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as reportsApi from "@/features/reports/api/reportsApi";
import type { ReportListItem } from "@/features/reports/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

export function useReports() {
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generatingAssessmentId, setGeneratingAssessmentId] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await reportsApi.fetchReports();
      setReports(items);
    } catch (err) {
      setError(messageFor(err, "Could not load reports."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const generate = useCallback(
    async (assessmentId: string, assessmentName: string) => {
      setGeneratingAssessmentId(assessmentId);
      try {
        await reportsApi.generateReport(assessmentId);
        toast.success(`Report generated for "${assessmentName}".`);
        await load();
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not generate the report."));
        return false;
      } finally {
        setGeneratingAssessmentId(null);
      }
    },
    [load, toast]
  );

  const download = useCallback(
    async (reportId: string, assessmentName: string) => {
      setDownloadingId(reportId);
      try {
        await reportsApi.downloadReportPdf(reportId, `promptshield-report-${assessmentName}`);
      } catch (err) {
        toast.error(messageFor(err, "Could not download the report."));
      } finally {
        setDownloadingId(null);
      }
    },
    [toast]
  );

  const remove = useCallback(
    async (reportId: string, assessmentName: string) => {
      try {
        await reportsApi.deleteReport(reportId);
        toast.success(`Report for "${assessmentName}" was deleted.`);
        await load();
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not delete the report."));
        return false;
      }
    },
    [load, toast]
  );

  return {
    reports,
    isLoading,
    error,
    reload: load,
    generate,
    generatingAssessmentId,
    download,
    downloadingId,
    remove,
  };
}