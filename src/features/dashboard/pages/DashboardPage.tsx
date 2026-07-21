import { ShieldAlert, Crosshair, ListChecks, AlertTriangle } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { StatCard } from "@/components/shared/StatCard";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import type { StatCardData } from "@/types";

/**
 * Static placeholder data for the dashboard stat cards. This is
 * presentational only — no fetching, no backend, no scan logic.
 */
const STAT_CARDS: StatCardData[] = [
  {
    id: "assessments-run",
    label: "Assessments Run",
    value: "—",
    helpText: "No assessments yet",
    icon: ShieldAlert,
    trend: "flat",
  },
  {
    id: "active-targets",
    label: "Active Targets",
    value: "—",
    helpText: "No targets configured",
    icon: Crosshair,
    trend: "flat",
  },
  {
    id: "payloads-catalogued",
    label: "Payloads Catalogued",
    value: "—",
    helpText: "Library is empty",
    icon: ListChecks,
    trend: "flat",
  },
  {
    id: "open-findings",
    label: "Open Findings",
    value: "—",
    helpText: "Nothing to report",
    icon: AlertTriangle,
    trend: "flat",
  },
];

export function DashboardPage() {
  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Overview of your LLM security testing workspace."
        actions={<Button size="sm">New Assessment</Button>}
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {STAT_CARDS.map((card, i) => (
          <StatCard key={card.id} data={card} index={i} />
        ))}
      </div>

      <EmptyState
        icon={ShieldAlert}
        title="No assessment activity yet"
        description="Once you connect a target and run your first assessment, results and OWASP LLM Top 10 coverage will appear here."
      />
    </>
  );
}
