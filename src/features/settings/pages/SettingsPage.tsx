import { Settings } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";

export function SettingsPage() {
  return (
    <>
      <PageHeader
        title="Settings"
        description="Workspace, notification, and integration preferences."
      />
      <EmptyState
        icon={Settings}
        title="Nothing to configure yet"
        description="Workspace settings and preferences will be available here."
      />
    </>
  );
}
