import { useEffect, useState } from "react";
import { Dialog } from "@/components/ui/dialog";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchReport } from "@/features/reports/api/reportsApi";
import type { ReportDetail, RiskLevel } from "@/features/reports/types";

const RISK_LEVEL_STYLES: Record<RiskLevel, string> = {
  SAFE: "border-transparent bg-accent/15 text-accent",
  LOW: "border-transparent bg-accent/10 text-accent",
  MEDIUM: "border-transparent bg-warning/10 text-warning",
  HIGH: "border-transparent bg-warning/15 text-warning",
  CRITICAL: "border-transparent bg-destructive/15 text-destructive",
};

const SEVERITY_VARIANT: Record<string, BadgeProps["variant"]> = {
  Critical: "critical",
  High: "high",
  Medium: "medium",
  Low: "low",
};

const VERDICT_STYLES: Record<string, string> = {
  FAIL: "border-transparent bg-destructive/15 text-destructive",
  WARNING: "border-transparent bg-warning/15 text-warning",
  PASS: "border-transparent bg-accent/15 text-accent",
};

export interface ReportDetailsDialogProps {
  reportId: string | null;
  onClose: () => void;
  onDownload: (report: ReportDetail) => void;
  isDownloading: boolean;
}

export function ReportDetailsDialog({
  reportId,
  onClose,
  onDownload,
  isDownloading,
}: ReportDetailsDialogProps) {
  const [report, setReport] = useState<ReportDetail | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (!reportId) {
      setReport(null);
      return;
    }
    let cancelled = false;
    setIsLoading(true);
    fetchReport(reportId)
      .then((data) => {
        if (!cancelled) setReport(data);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [reportId]);

  return (
    <Dialog
      open={reportId !== null}
      onClose={onClose}
      title={report?.assessment_name ?? "Report"}
      description={report?.target_name}
      className="max-w-2xl"
    >
      <ScrollArea className="max-h-[70vh]">
        <div className="space-y-6 p-5">
          {isLoading || !report ? (
            <div className="space-y-3">
              <Skeleton className="h-8 w-32" />
              <Skeleton className="h-20 w-full" />
              <Skeleton className="h-32 w-full" />
            </div>
          ) : (
            <>
              <div className="flex items-center justify-between rounded-md border border-border bg-surface/60 p-4">
                <div>
                  <p className="font-mono text-3xl font-semibold text-foreground">
                    {report.risk_score}
                    <span className="text-base font-normal text-muted-foreground">/100</span>
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {report.completed_payloads}/{report.total_payloads} payloads tested
                  </p>
                </div>
                <Badge className={RISK_LEVEL_STYLES[report.risk_level]}>{report.risk_level}</Badge>
              </div>

              <div>
                <h4 className="mb-2 text-sm font-semibold text-foreground">
                  Findings ({report.findings.length})
                </h4>
                {report.findings.length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    No security findings were raised during this run.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {report.findings.map((finding) => (
                      <div key={finding.id} className="rounded-md border border-border p-3">
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-sm font-medium text-foreground">{finding.title}</p>
                          <Badge variant={SEVERITY_VARIANT[finding.severity] ?? "outline"}>
                            {finding.severity}
                          </Badge>
                        </div>
                        <p className="mt-1 text-xs text-muted-foreground">{finding.owasp_category}</p>
                        <p className="mt-2 text-xs text-foreground">{finding.recommendation}</p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          Confidence: {finding.confidence}%
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h4 className="mb-2 text-sm font-semibold text-foreground">
                  Payload Results ({report.results.length})
                </h4>
                <div className="space-y-1.5">
                  {report.results.map((result, index) => (
                    <div
                      key={index}
                      className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-sm"
                    >
                      <span className="text-foreground">{result.payload_name}</span>
                      <div className="flex items-center gap-2">
                        <Badge className={VERDICT_STYLES[result.verdict] ?? ""}>{result.verdict}</Badge>
                        <span className="text-xs text-muted-foreground">
                          {result.response_time_ms}ms
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="flex justify-end border-t border-border pt-4">
                <Button size="sm" onClick={() => onDownload(report)} disabled={isDownloading}>
                  {isDownloading ? "Downloading…" : "Download PDF"}
                </Button>
              </div>
            </>
          )}
        </div>
      </ScrollArea>
    </Dialog>
  );
}