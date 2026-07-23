import { useCallback, useEffect, useState, type ReactNode } from "react";
import { AlertTriangle } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { ApiError } from "@/lib/api/client";
import * as analyticsApi from "@/features/analytics/api/analyticsApi";
import type { AnalyticsCount, AnalyticsResponse } from "@/features/analytics/types";

const BAR_COLORS = ["bg-primary", "bg-accent", "bg-warning", "bg-destructive"];

function messageFor(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback;
}

function maxCount(items: AnalyticsCount[]): number {
  return Math.max(1, ...items.map((item) => item.count));
}

function formatDay(label: string): string {
  const date = new Date(`${label}T00:00:00`);
  return Number.isNaN(date.getTime())
    ? label
    : date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function BarList({ items, emptyLabel = "No data yet." }: { items: AnalyticsCount[]; emptyLabel?: string }) {
  if (items.length === 0) return <p className="text-sm text-muted-foreground">{emptyLabel}</p>;
  const maximum = maxCount(items);

  return (
    <div className="space-y-4">
      {items.map((item, index) => (
        <div key={item.label} className="space-y-1.5">
          <div className="flex items-center justify-between gap-3 text-sm">
            <span className="truncate text-foreground">{item.label}</span>
            <span className="font-mono text-muted-foreground">{item.count}</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full border border-border bg-white/5">
            <div
              className={`h-full rounded-full transition-all duration-500 ${BAR_COLORS[index % BAR_COLORS.length]}`}
              style={{ width: `${(item.count / maximum) * 100}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function ChartCard({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

export function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<AnalyticsResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      setAnalytics(await analyticsApi.fetchAnalytics());
    } catch (loadError) {
      setError(messageFor(loadError, "Could not load analytics."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <>
      <PageHeader
        title="Analytics"
        description="Trends across assessments, findings, and severity over time."
      />

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {[0, 1, 2, 3, 4, 5].map((index) => (
            <Skeleton key={index} className="h-64 w-full rounded-lg" />
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load analytics" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={load}>
              Retry
            </Button>
          </div>
        </div>
      ) : analytics ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <ChartCard title="Executions Over Time" description="Number of executions started on each day.">
            {analytics.executions_over_time.length === 0 ? (
              <p className="text-sm text-muted-foreground">No executions yet.</p>
            ) : (
              <div className="flex h-48 items-end gap-2 overflow-x-auto pb-6">
                {analytics.executions_over_time.map((item) => {
                  const height = (item.count / maxCount(analytics.executions_over_time)) * 100;
                  return (
                    <div key={item.label} className="flex min-w-10 flex-1 flex-col items-center gap-2">
                      <span className="font-mono text-xs text-muted-foreground">{item.count}</span>
                      <div className="flex h-28 w-full items-end">
                        <div
                          className="w-full rounded-t-md bg-primary transition-all duration-500"
                          style={{ height: `${Math.max(4, height)}%` }}
                          title={`${item.count} executions on ${item.label}`}
                        />
                      </div>
                      <span className="text-[11px] text-muted-foreground">{formatDay(item.label)}</span>
                    </div>
                  );
                })}
              </div>
            )}
          </ChartCard>

          <ChartCard title="Severity Distribution" description="Severity across security findings.">
            <BarList items={analytics.severity_distribution} />
          </ChartCard>

          <ChartCard title="Verdict Distribution" description="PASS, FAIL, and WARNING results.">
            <BarList items={analytics.verdict_distribution} />
          </ChartCard>

          <ChartCard title="Success vs Failed Executions" description="Completed and failed execution totals.">
            <BarList items={analytics.success_failed_executions} />
          </ChartCard>

          <ChartCard title="Target-wise Statistics" description="Execution outcomes grouped by target.">
            {analytics.target_statistics.length === 0 ? (
              <p className="text-sm text-muted-foreground">No target activity yet.</p>
            ) : (
              <div className="space-y-3">
                {analytics.target_statistics.map((target) => (
                  <div
                    key={target.target_name}
                    className="flex items-center gap-3 border-b border-border pb-3 last:border-0 last:pb-0"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-foreground">{target.target_name}</p>
                      <p className="text-xs text-muted-foreground">
                        {target.completed} completed, {target.failed} failed
                      </p>
                    </div>
                    <Badge variant="info">{target.executions} runs</Badge>
                  </div>
                ))}
              </div>
            )}
          </ChartCard>

          <ChartCard title="Payload Category Usage" description="Categories used across execution results.">
            <BarList
              items={analytics.payload_category_usage.map((item) => ({
                label: item.category,
                count: item.usage_count,
              }))}
            />
          </ChartCard>
        </div>
      ) : null}
    </>
  );
}
