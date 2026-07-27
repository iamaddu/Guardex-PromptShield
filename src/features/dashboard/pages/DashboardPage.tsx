import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  CloudDownload,
  Crosshair,
  Inbox,
  ListChecks,
  PlayCircle,
  ShieldAlert,
} from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { StatCard } from "@/components/shared/StatCard";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Progress, type ProgressProps } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError } from "@/lib/api/client";
import { useAuth } from "@/features/auth/context/AuthContext";
import * as assessmentsApi from "@/features/assessments/api/assessmentsApi";
import type { Assessment } from "@/features/assessments/types";
import * as targetsApi from "@/features/targets/api/targetsApi";
import * as payloadsApi from "@/features/payload-library/api/payloadsApi";
import type { Payload } from "@/features/payload-library/types";
import { PAYLOAD_CATEGORIES } from "@/features/payload-library/constants";
import * as ingestionApi from "@/features/ingestion/api/ingestionApi";
import type { ExternalSource } from "@/features/ingestion/types";
import * as executionsApi from "@/features/execution/api/executionsApi";
import type { ExecutionStatus, ExecutionSummary } from "@/features/execution/types";
import * as findingsApi from "@/features/findings/api/findingsApi";
import type { Finding, FindingSeverity } from "@/features/findings/types";
import type { StatCardData } from "@/types";

interface DashboardData {
  assessments: Assessment[];
  activeTargetCount: number;
  targetCount: number;
  payloads: Payload[];
  payloadCount: number;
  externalSources: ExternalSource[];
  executions: ExecutionSummary[];
  findings: Finding[];
}

interface ActivityItem {
  id: string;
  label: string;
  detail: string;
  timestamp: string;
  icon: typeof Activity;
}

const EXECUTION_BADGE_VARIANT: Record<ExecutionStatus, NonNullable<BadgeProps["variant"]>> = {
  Queued: "info",
  Running: "medium",
  Completed: "low",
  Failed: "critical",
};

const SEVERITIES: FindingSeverity[] = ["Critical", "High", "Medium", "Low"];

const RISK_BUCKETS: { label: string; min: number; max: number; variant: "critical" | "medium" | "low" }[] = [
  { label: "Critical (75-100)", min: 75, max: 100, variant: "critical" },
  { label: "High (50-74)", min: 50, max: 74, variant: "critical" },
  { label: "Medium (25-49)", min: 25, max: 49, variant: "medium" },
  { label: "Low (0-24)", min: 0, max: 24, variant: "low" },
];

const SEVERITY_PROGRESS_VARIANT: Record<
  FindingSeverity,
  NonNullable<ProgressProps["variant"]>
> = {
  Critical: "critical",
  High: "critical",
  Medium: "medium",
  Low: "low",
};

function formatTimestamp(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function messageFor(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback;
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();
  const { hasRole } = useAuth();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [assessments, targets, payloads, executions, findings, externalSources] = await Promise.all([
        assessmentsApi.fetchAssessments(),
        targetsApi.fetchTargets(),
        payloadsApi.fetchPayloads(),
        executionsApi.fetchExecutions(),
        findingsApi.fetchFindings(),
        // Ingestion is a smaller, newer surface than the rest of the dashboard --
        // if it fails for any reason, the rest of the dashboard shouldn't go
        // down with it, so this one branch degrades to an empty list instead
        // of rejecting the whole Promise.all.
        ingestionApi.fetchExternalSources().catch(() => ({ items: [], count: 0 })),
      ]);
      setData({
        assessments: assessments.items,
        activeTargetCount: targets.items.filter((target) => target.status === "active").length,
        targetCount: targets.count,
        payloads: payloads.items,
        payloadCount: payloads.count,
        externalSources: externalSources.items,
        executions: executions.items,
        findings: findings.items,
      });
    } catch (loadError) {
      setError(messageFor(loadError, "Could not load dashboard data."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const assessmentNames = useMemo(
    () => new Map(data?.assessments.map((assessment) => [assessment.id, assessment.name]) ?? []),
    [data?.assessments]
  );

  const severityCounts = useMemo(() => {
    const counts = Object.fromEntries(SEVERITIES.map((severity) => [severity, 0])) as Record<
      FindingSeverity,
      number
    >;
    for (const finding of data?.findings ?? []) counts[finding.severity] += 1;
    return counts;
  }, [data?.findings]);

  const recentActivity = useMemo<ActivityItem[]>(() => {
    if (!data) return [];
    const assessmentActivity = data.assessments.map((assessment) => ({
      id: `assessment-${assessment.id}`,
      label: "Assessment updated",
      detail: assessment.name,
      timestamp: assessment.updated_at,
      icon: ShieldAlert,
    }));
    const executionActivity = data.executions.map((execution) => ({
      id: `execution-${execution.id}`,
      label: `Execution ${execution.status.toLowerCase()}`,
      detail: assessmentNames.get(execution.assessment_id) ?? "Deleted assessment",
      timestamp: execution.completed_at ?? execution.started_at ?? "",
      icon: PlayCircle,
    }));
    const findingActivity = data.findings.map((finding) => ({
      id: `finding-${finding.id}`,
      label: "Finding discovered",
      detail: finding.title,
      timestamp: finding.created_at,
      icon: AlertTriangle,
    }));
    return [...assessmentActivity, ...executionActivity, ...findingActivity]
      .sort((left, right) => new Date(right.timestamp).getTime() - new Date(left.timestamp).getTime())
      .slice(0, 5);
  }, [assessmentNames, data]);

  const sortedExecutions = useMemo(
    () =>
      [...(data?.executions ?? [])]
        .sort(
          (left, right) =>
            new Date(right.started_at ?? 0).getTime() - new Date(left.started_at ?? 0).getTime()
        )
        .slice(0, 5),
    [data?.executions]
  );

  const pendingApprovalCount = useMemo(
    () => data?.payloads.filter((payload) => payload.status === "pending_approval").length ?? 0,
    [data?.payloads]
  );

  const implementedSources = useMemo(
    () => data?.externalSources.filter((source) => source.implemented) ?? [],
    [data?.externalSources]
  );

  // Counts how many payloads carry each OWASP LLM Top 10 category, so the
  // library's coverage gaps are visible at a glance. A payload can list
  // more than one category, so these counts can add up to more than the
  // total payload count -- that's expected, not a bug.
  const categoryDistribution = useMemo(() => {
    const counts = new Map<string, number>(PAYLOAD_CATEGORIES.map((category) => [category, 0]));
    for (const payload of data?.payloads ?? []) {
      for (const category of payload.categories) {
        counts.set(category, (counts.get(category) ?? 0) + 1);
      }
    }
    return PAYLOAD_CATEGORIES.map((category) => ({ label: category, count: counts.get(category) ?? 0 })).sort(
      (a, b) => b.count - a.count
    );
  }, [data?.payloads]);

  const maxCategoryCount = Math.max(1, ...categoryDistribution.map((c) => c.count));

  const riskDistribution = useMemo(() => {
    const payloads = data?.payloads ?? [];
    const scored = payloads.filter((p) => p.risk_score != null);
    const buckets = RISK_BUCKETS.map((bucket) => ({
      ...bucket,
      count: scored.filter((p) => p.risk_score! >= bucket.min && p.risk_score! <= bucket.max).length,
    }));
    const unscored = payloads.length - scored.length;
    return { buckets, unscored, total: payloads.length };
  }, [data?.payloads]);

  const statCards: StatCardData[] = data
    ? [
        {
          id: "total-assessments",
          label: "Total Assessments",
          value: String(data.assessments.length),
          helpText: `${data.assessments.filter((assessment) => assessment.status === "completed").length} completed`,
          icon: ShieldAlert,
          trend: "flat",
        },
        {
          id: "active-targets",
          label: "Active Targets",
          value: String(data.activeTargetCount),
          helpText: `${data.targetCount} total targets`,
          icon: Crosshair,
          trend: "flat",
        },
        {
          id: "total-payloads",
          label: "Total Payloads",
          value: String(data.payloadCount),
          helpText: "Payloads catalogued",
          icon: ListChecks,
          trend: "flat",
        },
        {
          id: "total-executions",
          label: "Total Executions",
          value: String(data.executions.length),
          helpText: `${data.executions.filter((execution) => execution.status === "Completed").length} completed`,
          icon: PlayCircle,
          trend: "flat",
        },
        {
          id: "total-findings",
          label: "Total Findings",
          value: String(data.findings.length),
          helpText: `${severityCounts.Critical + severityCounts.High} high severity`,
          icon: AlertTriangle,
          trend: "flat",
        },
        {
          id: "pending-approval",
          label: "Pending Review",
          value: String(pendingApprovalCount),
          helpText: pendingApprovalCount > 0 ? "Awaiting Admin approval" : "Nothing waiting",
          icon: Inbox,
          trend: "flat",
        },
      ]
    : [];

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Overview of your LLM security testing workspace."
        actions={<Button size="sm">New Assessment</Button>}
      />

      {isLoading ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-6">
            {[0, 1, 2, 3, 4, 5].map((index) => (
              <Skeleton key={index} className="h-32 w-full rounded-lg" />
            ))}
          </div>
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Skeleton className="h-72 w-full rounded-lg" />
            <Skeleton className="h-72 w-full rounded-lg" />
          </div>
        </>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load dashboard" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={load}>
              Retry
            </Button>
          </div>
        </div>
      ) : data ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-6">
            {statCards.map((card, index) => (
              <StatCard key={card.id} data={card} index={index} />
            ))}
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Recent Activity</CardTitle>
                <CardDescription>Latest changes across your workspace.</CardDescription>
              </CardHeader>
              <CardContent>
                {recentActivity.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No activity yet.</p>
                ) : (
                  <div className="divide-y divide-border">
                    {recentActivity.map((activity) => {
                      const Icon = activity.icon;
                      return (
                        <div
                          key={activity.id}
                          className="flex items-center gap-3 py-3 first:pt-0 last:pb-0"
                        >
                          <div className="rounded-md bg-primary/10 p-2 text-primary">
                            <Icon className="size-4" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-sm font-medium text-foreground">
                              {activity.label}
                            </p>
                            <p className="truncate text-xs text-muted-foreground">
                              {activity.detail}
                            </p>
                          </div>
                          <time className="shrink-0 text-xs text-muted-foreground">
                            {formatTimestamp(activity.timestamp)}
                          </time>
                        </div>
                      );
                    })}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Latest Executions</CardTitle>
                <CardDescription>Most recent assessment runs and their status.</CardDescription>
              </CardHeader>
              <CardContent>
                {sortedExecutions.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No executions yet.</p>
                ) : (
                  <div className="space-y-4">
                    {sortedExecutions.map((execution) => (
                      <div key={execution.id} className="space-y-2">
                        <div className="flex items-center justify-between gap-3">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-foreground">
                              {assessmentNames.get(execution.assessment_id) ?? "Deleted assessment"}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              {formatTimestamp(execution.started_at)}
                            </p>
                          </div>
                          <Badge variant={EXECUTION_BADGE_VARIANT[execution.status]}>
                            {execution.status}
                          </Badge>
                        </div>
                        <Progress
                          value={execution.progress}
                          variant={
                            execution.status === "Failed"
                              ? "critical"
                              : execution.status === "Completed"
                                ? "low"
                                : "medium"
                          }
                        />
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Severity Summary</CardTitle>
                <CardDescription>Finding distribution across severity levels.</CardDescription>
              </CardHeader>
              <CardContent>
                {data.findings.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No findings yet.</p>
                ) : (
                  <div className="grid gap-4 sm:grid-cols-2">
                    {SEVERITIES.map((severity) => (
                      <div key={severity} className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-foreground">{severity}</span>
                          <span className="font-mono text-muted-foreground">
                            {severityCounts[severity]}
                          </span>
                        </div>
                        <Progress
                          value={(severityCounts[severity] / data.findings.length) * 100}
                          variant={SEVERITY_PROGRESS_VARIANT[severity]}
                        />
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Ingestion Pipeline</CardTitle>
                <CardDescription>External sources feeding the Payload Library.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between rounded-md border border-border bg-surface/60 p-3">
                  <div>
                    <p className="text-2xl font-semibold text-foreground">{pendingApprovalCount}</p>
                    <p className="text-xs text-muted-foreground">Payloads awaiting review</p>
                  </div>
                  <Button variant="secondary" size="sm" onClick={() => navigate("/payload-library?status=pending_approval")}>
                    Review
                  </Button>
                </div>

                {implementedSources.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No sources configured yet.</p>
                ) : (
                  <div className="divide-y divide-border">
                    {implementedSources.map((source) => (
                      <div key={source.key} className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                        <div className="min-w-0">
                          <p className="truncate text-sm font-medium text-foreground">{source.label}</p>
                          <p className="truncate text-xs text-muted-foreground">
                            {source.last_run
                              ? `${source.last_run.created_count} new · ${formatTimestamp(source.last_run.started_at)}`
                              : "Never synced"}
                          </p>
                        </div>
                        {source.last_run ? (
                          <Badge variant={source.last_run.status === "failed" ? "critical" : "low"}>
                            {source.last_run.status}
                          </Badge>
                        ) : null}
                      </div>
                    ))}
                  </div>
                )}

                {hasRole("Admin", "Analyst") ? (
                  <Button variant="ghost" size="sm" className="w-full" onClick={() => navigate("/ingestion-sources")}>
                    <CloudDownload className="size-4" />
                    Manage Sources
                  </Button>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>OWASP LLM Top 10 Coverage</CardTitle>
                <CardDescription>Payload count per attack category (a payload may span more than one).</CardDescription>
              </CardHeader>
              <CardContent>
                {data.payloads.length === 0 ? (
                  <p className="text-sm text-muted-foreground">No payloads yet.</p>
                ) : (
                  <div className="space-y-2.5">
                    {categoryDistribution.map(({ label, count }) => (
                      <div key={label} className="space-y-1">
                        <div className="flex items-center justify-between text-xs">
                          <span className="truncate text-foreground">{label}</span>
                          <span className="shrink-0 font-mono text-muted-foreground">{count}</span>
                        </div>
                        <Progress value={(count / maxCategoryCount) * 100} />
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Risk Score Distribution</CardTitle>
                <CardDescription>
                  Manually-rated risk across the library.{" "}
                  {riskDistribution.unscored > 0 ? `${riskDistribution.unscored} payload(s) not yet scored.` : ""}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {riskDistribution.total === 0 ? (
                  <p className="text-sm text-muted-foreground">No payloads yet.</p>
                ) : (
                  <div className="grid gap-4 sm:grid-cols-2">
                    {riskDistribution.buckets.map((bucket) => (
                      <div key={bucket.label} className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-foreground">{bucket.label}</span>
                          <span className="font-mono text-muted-foreground">{bucket.count}</span>
                        </div>
                        <Progress value={(bucket.count / riskDistribution.total) * 100} variant={bucket.variant} />
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      ) : null}
    </>
  );
}
