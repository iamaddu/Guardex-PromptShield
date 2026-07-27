import { AlertTriangle, CloudDownload, ExternalLink, RefreshCw } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useIngestionSources } from "@/features/ingestion/hooks/useIngestionSources";
import type { ExternalSource, IngestionRunStatus } from "@/features/ingestion/types";

const RUN_STATUS_BADGE_VARIANT: Record<IngestionRunStatus, "low" | "info" | "critical"> = {
  success: "low",
  running: "info",
  failed: "critical",
};

function formatRelativeTime(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const diffMinutes = Math.round(diffMs / 60000);
  if (diffMinutes < 1) return "just now";
  if (diffMinutes < 60) return `${diffMinutes}m ago`;
  const diffHours = Math.round(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.round(diffHours / 24);
  return `${diffDays}d ago`;
}

function SourceCard({
  source,
  isSyncing,
  onSync,
}: {
  source: ExternalSource;
  isSyncing: boolean;
  onSync: (source: ExternalSource) => void;
}) {
  const { last_run: lastRun } = source;

  return (
    <Card>
      <CardContent className="flex flex-col gap-3 p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0 space-y-1">
            <div className="flex items-center gap-2">
              <h3 className="truncate text-base font-semibold text-foreground">{source.label}</h3>
              {!source.implemented ? <Badge variant="secondary">Planned</Badge> : null}
            </div>
            <p className="text-sm text-muted-foreground">{source.description}</p>
          </div>
          <a
            href={source.homepage_url}
            target="_blank"
            rel="noreferrer"
            className="shrink-0 text-muted-foreground hover:text-foreground"
            aria-label={`Open ${source.label} homepage`}
          >
            <ExternalLink className="size-4" />
          </a>
        </div>

        {lastRun ? (
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
            <Badge variant={RUN_STATUS_BADGE_VARIANT[lastRun.status]}>{lastRun.status}</Badge>
            <span>Last synced {formatRelativeTime(lastRun.started_at)}</span>
            {lastRun.status === "success" ? (
              <span>
                {lastRun.fetched_count} fetched · {lastRun.created_count} new · {lastRun.duplicate_count}{" "}
                already known
              </span>
            ) : lastRun.status === "failed" && lastRun.error_message ? (
              <span className="text-destructive">{lastRun.error_message}</span>
            ) : null}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground">Never synced.</p>
        )}

        <div className="mt-auto flex justify-end border-t border-border pt-3">
          <Button
            variant="secondary"
            size="sm"
            disabled={!source.implemented || isSyncing}
            onClick={() => onSync(source)}
            title={!source.implemented ? "This source isn't wired up yet." : undefined}
          >
            <RefreshCw className={`size-4 ${isSyncing ? "animate-spin" : ""}`} />
            {isSyncing ? "Syncing…" : "Sync now"}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

export function IngestionSourcesPage() {
  const { sources, isLoading, error, reload, sync, syncingKey } = useIngestionSources();

  return (
    <>
      <PageHeader
        title="External Payload Sources"
        description="Pull in new attack payloads from public research sources. Everything lands as Pending Approval in the Payload Library until an Admin reviews it."
      />

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Card key={i}>
              <CardContent className="space-y-4 p-6">
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-8 w-24" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load external sources" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={reload}>
              Retry
            </Button>
          </div>
        </div>
      ) : sources.length === 0 ? (
        <EmptyState icon={CloudDownload} title="No sources configured" description="Nothing to sync yet." />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {sources.map((source) => (
            <SourceCard
              key={source.key}
              source={source}
              isSyncing={syncingKey === source.key}
              onSync={sync}
            />
          ))}
        </div>
      )}
    </>
  );
}
