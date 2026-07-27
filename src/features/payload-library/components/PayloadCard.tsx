import { motion } from "framer-motion";
import { Check, History, Pencil, Trash2, X } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/features/auth/context/AuthContext";
import { SEVERITY_BADGE_VARIANT, SEVERITY_LABEL, STATUS_BADGE_VARIANT, STATUS_LABEL } from "@/features/payload-library/constants";
import type { Payload } from "@/features/payload-library/types";

interface PayloadCardProps {
  payload: Payload;
  index: number;
  onEdit: (payload: Payload) => void;
  onDelete: (payload: Payload) => void;
  onApprove?: (payload: Payload) => void;
  onReject?: (payload: Payload) => void;
  onViewHistory: (payload: Payload) => void;
  /** Bulk-select mode (project step 10). Omit entirely outside of a bulk-selection context. */
  selected?: boolean;
  onToggleSelect?: (payload: Payload) => void;
}

export function PayloadCard({
  payload,
  index,
  onEdit,
  onDelete,
  onApprove,
  onReject,
  onViewHistory,
  selected,
  onToggleSelect,
}: PayloadCardProps) {
  const { hasRole } = useAuth();
  // Approve/reject is the review gate for unreviewed external content (see
  // POST /payloads/{id}/approve|reject) -- Admin only, same as on the backend.
  const canReview = payload.status === "pending_approval" && hasRole("Admin");
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: index * 0.04, ease: "easeOut" }}
    >
      <Card className={`flex h-full flex-col ${selected ? "ring-2 ring-primary" : ""}`}>
        <CardContent className="flex flex-1 flex-col gap-3 p-6">
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 items-start gap-2.5">
              {onToggleSelect ? (
                <input
                  type="checkbox"
                  className="mt-1 size-4 shrink-0 rounded border-border accent-primary"
                  checked={Boolean(selected)}
                  onChange={() => onToggleSelect(payload)}
                  aria-label={`Select ${payload.name}`}
                />
              ) : null}
              <div className="min-w-0 space-y-1">
                <h3 className="truncate text-base font-semibold text-foreground">{payload.name}</h3>
                <p className="truncate text-xs text-muted-foreground">
                  {payload.categories.join(" • ")}
                  {payload.owasp_mapping ? ` • ${payload.owasp_mapping}` : ""}
                </p>
              </div>
            </div>
            <div className="flex shrink-0 flex-col items-end gap-1.5">
              <Badge variant={SEVERITY_BADGE_VARIANT[payload.severity]}>
                {SEVERITY_LABEL[payload.severity]}
              </Badge>
              {payload.status !== "active" ? (
                <Badge variant={STATUS_BADGE_VARIANT[payload.status]}>
                  {STATUS_LABEL[payload.status]}
                </Badge>
              ) : null}
            </div>
          </div>

          {payload.description ? (
            <p className="line-clamp-2 text-sm text-muted-foreground">{payload.description}</p>
          ) : (
            <p className="text-sm italic text-muted-foreground/70">No description provided.</p>
          )}

          <div className="rounded-md border border-border bg-surface/60 p-3">
            <p className="line-clamp-3 font-mono text-xs text-muted-foreground">{payload.prompt}</p>
          </div>

          {payload.tags.length > 0 ? (
            <div className="flex flex-wrap gap-1.5">
              {payload.tags.map((tag) => (
                <Badge key={tag} variant="secondary">
                  {tag}
                </Badge>
              ))}
            </div>
          ) : null}

          {payload.risk_score != null || payload.source || payload.author ? (
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
              {payload.risk_score != null ? <span>Risk: {payload.risk_score}/100</span> : null}
              {payload.source ? <span>Source: {payload.source}</span> : null}
              {payload.author ? <span>Author: {payload.author}</span> : null}
              <span>v{payload.version}</span>
            </div>
          ) : null}

          {canReview ? (
            <div className="mt-auto flex items-center justify-end gap-1 border-t border-border pt-3">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => onReject?.(payload)}
                aria-label={`Reject ${payload.name}`}
              >
                <X className="size-4" />
                Reject
              </Button>
              <Button size="sm" onClick={() => onApprove?.(payload)} aria-label={`Approve ${payload.name}`}>
                <Check className="size-4" />
                Approve
              </Button>
            </div>
          ) : null}

          <div className="mt-auto flex items-center justify-end gap-1 border-t border-border pt-3">
            <Button
              variant="ghost"
              size="icon"
              aria-label={`View history for ${payload.name}`}
              onClick={() => onViewHistory(payload)}
            >
              <History className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Edit ${payload.name}`}
              onClick={() => onEdit(payload)}
            >
              <Pencil className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Delete ${payload.name}`}
              onClick={() => onDelete(payload)}
            >
              <Trash2 className="size-4 text-destructive" />
            </Button>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}