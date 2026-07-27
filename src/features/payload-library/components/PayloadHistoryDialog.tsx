import { History, RotateCcw } from "lucide-react";
import { Dialog } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/shared/EmptyState";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/features/auth/context/AuthContext";
import { usePayloadHistory } from "@/features/payload-library/hooks/usePayloadHistory";
import { SEVERITY_BADGE_VARIANT } from "@/features/payload-library/constants";
import type { Payload } from "@/features/payload-library/types";

interface PayloadHistoryDialogProps {
  open: boolean;
  onClose: () => void;
  payload?: Payload;
  /** Called with the updated payload after a successful rollback, so the list view can patch its state. */
  onRolledBack: (payload: Payload) => void;
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function PayloadHistoryDialog({ open, onClose, payload, onRolledBack }: PayloadHistoryDialogProps) {
  const { hasRole } = useAuth();
  const { versions, isLoading, error, rollback, rollingBackVersion } = usePayloadHistory(
    open ? payload?.id : undefined
  );
  const canRollback = hasRole("Admin", "Analyst");

  if (!payload) return null;

  async function handleRollback(version: number) {
    const updated = await rollback(version);
    if (updated) onRolledBack(updated);
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={`Version History — ${payload.name}`}
      description={`Snapshots taken before each content change. The current live content is version ${payload.version}.`}
      className="max-w-2xl"
    >
      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      ) : error ? (
        <EmptyState icon={History} title="Couldn't load history" description={error} />
      ) : versions.length === 0 ? (
        <EmptyState
          icon={History}
          title="No history yet"
          description="This payload's content hasn't changed since it was created — nothing to show yet."
        />
      ) : (
        <div className="max-h-[60vh] space-y-3 overflow-y-auto pr-1">
          {versions.map((version) => (
            <div key={version.id} className="rounded-lg border border-border p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-foreground">Version {version.version}</span>
                    <Badge variant={SEVERITY_BADGE_VARIANT[version.severity]}>{version.severity}</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {formatDateTime(version.changed_at)}
                    {version.changed_by ? ` · superseded by an edit from ${version.changed_by}` : ""}
                  </p>
                </div>
                {canRollback ? (
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={rollingBackVersion === version.version}
                    onClick={() => handleRollback(version.version)}
                  >
                    <RotateCcw className="size-4" />
                    {rollingBackVersion === version.version ? "Restoring…" : "Restore"}
                  </Button>
                ) : null}
              </div>
              <p className="mt-3 line-clamp-3 whitespace-pre-wrap rounded bg-muted/50 p-2 text-xs text-muted-foreground">
                {version.prompt}
              </p>
            </div>
          ))}
        </div>
      )}
    </Dialog>
  );
}
