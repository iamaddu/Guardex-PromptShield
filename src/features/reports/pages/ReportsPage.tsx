import { FileText } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";

export function ReportsPage() {
  return (
    <>
      <PageHeader
        title="Reports"
        description="Generate and export findings for stakeholders and compliance."
        actions={
          <Button size="sm" variant="secondary">
            Export
          </Button>
        }
      />
      <EmptyState
        icon={FileText}
        title="No reports generated"
        description="Completed assessments can be compiled into shareable reports here."
      />
    </>
  );
}
