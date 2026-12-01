import { useState } from "react";
import { Crosshair, AlertTriangle } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useTargets } from "@/features/targets/hooks/useTargets";
import { TargetCard } from "@/features/targets/components/TargetCard";
import { TargetFormDialog } from "@/features/targets/components/TargetFormDialog";
import { DeleteTargetDialog } from "@/features/targets/components/DeleteTargetDialog";
import { GoldenSourceDialog } from "@/features/targets/components/GoldenSourceDialog";
import { AnalyzeTargetDialog } from "@/features/targets/components/AnalyzeTargetDialog";
import { RequireRole } from "@/components/auth/RequireRole";
import { useAuth } from "@/features/auth/context/AuthContext";
import type { Target } from "@/features/targets/types";

export function TargetsPage() {
  const { targets, isLoading, error, reload, add, edit, remove, justCreated, clearJustCreated, applyAnalyzed } =
    useTargets();
  const { hasRole } = useAuth();
  // Targets are the one resource that's Admin-only to mutate (see the
  // role matrix in app/api/routes/targets.py) -- everything else that
  // creates/edits/deletes allows Analyst too.
  const canManageTargets = hasRole("Admin");
  // Golden Source is assessment-configuration data, not a destructive
  // Admin-only action -- the backend allows Admin OR Analyst to view
  // and set it (only removing it entirely is Admin-only, enforced
  // server-side; the button itself is shown to both roles).
  const canManageGoldenSource = hasRole("Admin", "Analyst");

  const [isAddOpen, setIsAddOpen] = useState(false);
  const [editingTarget, setEditingTarget] = useState<Target | undefined>(undefined);
  const [deletingTarget, setDeletingTarget] = useState<Target | undefined>(undefined);
  const [goldenSourceTarget, setGoldenSourceTarget] = useState<Target | undefined>(undefined);

  return (
    <>
      <PageHeader
        title="Targets"
        description="Manage the LLM applications and endpoints you test against."
        actions={
          <RequireRole roles={["Admin"]}>
            <Button size="sm" onClick={() => setIsAddOpen(true)}>
              Add Target
            </Button>
          </RequireRole>
        }
      />

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Card key={i}>
              <CardContent className="space-y-4 p-6">
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-1/2" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState
            icon={AlertTriangle}
            title="Couldn't load targets"
            description={error}
          />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={reload}>
              Retry
            </Button>
          </div>
        </div>
      ) : targets.length === 0 ? (
        <EmptyState
          icon={Crosshair}
          title="No targets configured"
          description="Register a chatbot or LLM endpoint here to start scoping assessments against it."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {targets.map((target, i) => (
            <TargetCard
              key={target.id}
              target={target}
              index={i}
              onEdit={canManageTargets ? setEditingTarget : undefined}
              onDelete={canManageTargets ? setDeletingTarget : undefined}
              onManageGoldenSource={canManageGoldenSource ? setGoldenSourceTarget : undefined}
            />
          ))}
        </div>
      )}

      <TargetFormDialog
        open={isAddOpen}
        onClose={() => setIsAddOpen(false)}
        onSubmit={add}
      />

      <TargetFormDialog
        open={Boolean(editingTarget)}
        onClose={() => setEditingTarget(undefined)}
        target={editingTarget}
        onSubmit={(values) => {
          if (!editingTarget) return Promise.resolve(false);
          return edit(editingTarget.id, values);
        }}
      />

      <DeleteTargetDialog
        open={Boolean(deletingTarget)}
        onClose={() => setDeletingTarget(undefined)}
        target={deletingTarget}
        onConfirm={remove}
      />

      <GoldenSourceDialog
        open={Boolean(goldenSourceTarget)}
        onClose={() => setGoldenSourceTarget(undefined)}
        target={goldenSourceTarget}
        canEdit={canManageGoldenSource}
      />

      <AnalyzeTargetDialog
        open={Boolean(justCreated)}
        onClose={clearJustCreated}
        target={justCreated}
        onAnalyzed={applyAnalyzed}
      />
    </>
  );
}
