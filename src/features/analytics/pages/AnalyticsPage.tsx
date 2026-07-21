import { BarChart3 } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";

export function AnalyticsPage() {
  return (
    <>
      <PageHeader
        title="Analytics"
        description="Trends across assessments, findings, and severity over time."
      />
      <EmptyState
        icon={BarChart3}
        title="No analytics yet"
        description="Charts and trend breakdowns will populate here once assessment history exists."
      />
    </>
  );
}
