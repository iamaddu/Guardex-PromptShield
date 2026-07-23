import { Download, Eye, Trash2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { ReportListItem, RiskLevel } from "@/features/reports/types";

const RISK_LEVEL_STYLES: Record<RiskLevel, string> = {
  SAFE: "border-transparent bg-accent/15 text-accent",
  LOW: "border-transparent bg-accent/10 text-accent",
  MEDIUM: "border-transparent bg-warning/10 text-warning",
  HIGH: "border-transparent bg-warning/15 text-warning",
  CRITICAL: "border-transparent bg-destructive/15 text-destructive",
};

export interface ReportCardProps {
  report: ReportListItem;
  onView: (report: ReportListItem) => void;
  onDownload: (report: ReportListItem) => void;
  onDelete: (report: ReportListItem) => void;
  isDownloading: boolean;
}

export function ReportCard({ report, onView, onDownload, onDelete, isDownloading }: ReportCardProps) {
  const generatedAt = new Date(report.generated_at).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });

  return (
    <Card>
      <CardContent className="flex flex-col gap-4 p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <p className="font-semibold text-foreground">{report.assessment_name}</p>
            <p className="text-sm text-muted-foreground">{report.target_name}</p>
          </div>
          <Badge className={RISK_LEVEL_STYLES[report.risk_level]}>{report.risk_level}</Badge>
        </div>

        <div className="grid grid-cols-3 gap-2 rounded-md border border-border bg-surface/60 p-3 text-center">
          <div>
            <p className="font-mono text-lg font-semibold text-foreground">{report.risk_score}</p>
            <p className="text-xs text-muted-foreground">Risk Score</p>
          </div>
          <div>
            <p className="font-mono text-lg font-semibold text-foreground">{report.finding_count}</p>
            <p className="text-xs text-muted-foreground">Findings</p>
          </div>
          <div>
            <p className="font-mono text-lg font-semibold text-foreground">
              {report.completed_payloads}/{report.total_payloads}
            </p>
            <p className="text-xs text-muted-foreground">Payloads</p>
          </div>
        </div>

        <p className="text-xs text-muted-foreground">Generated {generatedAt}</p>

        <div className="flex gap-2 border-t border-border pt-4">
          <Button size="sm" variant="secondary" className="flex-1" onClick={() => onView(report)}>
            <Eye className="mr-1.5 size-3.5" />
            View
          </Button>
          <Button
            size="sm"
            className="flex-1"
            onClick={() => onDownload(report)}
            disabled={isDownloading}
          >
            <Download className="mr-1.5 size-3.5" />
            {isDownloading ? "Downloading…" : "Download PDF"}
          </Button>
          <Button
            size="icon"
            variant="ghost"
            aria-label={`Delete report for ${report.assessment_name}`}
            onClick={() => onDelete(report)}
          >
            <Trash2 className="size-4 text-destructive" />
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}