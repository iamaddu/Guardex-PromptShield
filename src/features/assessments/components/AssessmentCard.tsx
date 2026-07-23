import { motion } from "framer-motion";
import {
  Pencil,
  Trash2,
  Crosshair,
  Layers,
  Gauge,
  ShieldAlert,
  Eye,
  Download,
} from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ExecutionCard } from "@/features/execution/components/ExecutionCard";
import type { Execution } from "@/features/execution/types";
import { STATUS_LABEL } from "@/features/assessments/constants";
import type { Assessment, AssessmentStatus } from "@/features/assessments/types";

interface AssessmentCardProps {
  assessment: Assessment;
  index: number;
  onEdit: (assessment: Assessment) => void;
  onDelete: (assessment: Assessment) => void;
  onRunSettled: () => void;
  onViewResults: (assessment: Assessment, execution: Execution) => void;
  onViewReport: (assessment: Assessment) => void;
  onDownloadReport: (assessment: Assessment) => void;
  reportActionAssessmentId: string | null;
}

const STATUS_BADGE_VARIANT: Record<AssessmentStatus, NonNullable<BadgeProps["variant"]>> = {
  queued: "info",
  running: "medium",
  completed: "low",
  failed: "critical",
};

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function AssessmentCard({
  assessment,
  index,
  onEdit,
  onDelete,
  onRunSettled,
  onViewResults,
  onViewReport,
  onDownloadReport,
  reportActionAssessmentId,
}: AssessmentCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: index * 0.04, ease: "easeOut" }}
    >
      <Card className="flex h-full flex-col">
        <CardContent className="flex flex-1 flex-col gap-4 p-6">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0 space-y-1">
              <h3 className="truncate text-base font-semibold text-foreground">
                {assessment.name}
              </h3>
              <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <Crosshair className="size-3.5 shrink-0" />
                <span className="truncate">{assessment.target_name}</span>
              </div>
            </div>
            <Badge variant={STATUS_BADGE_VARIANT[assessment.status]}>
              {STATUS_LABEL[assessment.status]}
            </Badge>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <div className="rounded-md border border-border bg-surface/60 p-2.5 text-center">
              <div className="flex items-center justify-center gap-1 text-muted-foreground">
                <Layers className="size-3.5" />
              </div>
              <p className="mt-1 text-sm font-semibold text-foreground">
                {assessment.payload_count}
              </p>
              <p className="text-[11px] text-muted-foreground">Payloads</p>
            </div>
            <div className="rounded-md border border-border bg-surface/60 p-2.5 text-center">
              <div className="flex items-center justify-center gap-1 text-muted-foreground">
                <Gauge className="size-3.5" />
              </div>
              <p className="mt-1 text-sm font-semibold text-foreground">
                {assessment.risk_score === null ? "—" : assessment.risk_score.toFixed(0)}
              </p>
              <p className="text-[11px] text-muted-foreground">Risk Score</p>
            </div>
            <div className="rounded-md border border-border bg-surface/60 p-2.5 text-center">
              <div className="flex items-center justify-center gap-1 text-muted-foreground">
                <ShieldAlert className="size-3.5" />
              </div>
              <p className="mt-1 text-sm font-semibold text-foreground">
                {assessment.findings_count}
              </p>
              <p className="text-[11px] text-muted-foreground">Findings</p>
            </div>
          </div>

          <div className="mt-auto space-y-3 border-t border-border pt-4">
            <ExecutionCard
              assessment={assessment}
              onSettled={onRunSettled}
              onViewResults={onViewResults}
            />

            {assessment.status === "completed" ? (
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => onViewReport(assessment)}
                  disabled={reportActionAssessmentId !== null}
                >
                  <Eye className="mr-1.5 size-4" />
                  {reportActionAssessmentId === assessment.id ? "Preparing…" : "View Report"}
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => onDownloadReport(assessment)}
                  disabled={reportActionAssessmentId !== null}
                >
                  <Download className="mr-1.5 size-4" />
                  Download PDF
                </Button>
              </div>
            ) : null}

            <div className="flex items-center justify-between">
              <span className="text-xs text-muted-foreground">
                {formatDate(assessment.created_at)}
              </span>
              <div className="flex items-center gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Edit ${assessment.name}`}
                  onClick={() => onEdit(assessment)}
                >
                  <Pencil className="size-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Delete ${assessment.name}`}
                  onClick={() => onDelete(assessment)}
                >
                  <Trash2 className="size-4 text-destructive" />
                </Button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}