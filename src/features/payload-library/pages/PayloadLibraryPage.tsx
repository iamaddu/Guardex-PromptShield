import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Library, AlertTriangle, SearchX, X } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/features/auth/context/AuthContext";
import { usePayloads } from "@/features/payload-library/hooks/usePayloads";
import { PayloadCard } from "@/features/payload-library/components/PayloadCard";
import { PayloadFormDialog } from "@/features/payload-library/components/PayloadFormDialog";
import { DeletePayloadDialog } from "@/features/payload-library/components/DeletePayloadDialog";
import { BulkDeletePayloadsDialog } from "@/features/payload-library/components/BulkDeletePayloadsDialog";
import { PayloadHistoryDialog } from "@/features/payload-library/components/PayloadHistoryDialog";
import {
  PayloadFilters,
  INITIAL_PAYLOAD_FILTERS,
  type PayloadFiltersState,
} from "@/features/payload-library/components/PayloadFilters";
import type { Payload, PayloadStatus } from "@/features/payload-library/types";

export function PayloadLibraryPage() {
  const { payloads, isLoading, error, reload, add, edit, remove, approve, reject, bulkUpdateStatus, bulkDelete } =
    usePayloads();
  const { hasRole } = useAuth();
  const canBulkEdit = hasRole("Admin", "Analyst");

  const [searchParams] = useSearchParams();
  const [filters, setFilters] = useState<PayloadFiltersState>(() => {
    const statusParam = searchParams.get("status") as PayloadStatus | null;
    const validStatuses: PayloadStatus[] = ["active", "disabled", "pending_approval"];
    if (statusParam && validStatuses.includes(statusParam)) {
      return { ...INITIAL_PAYLOAD_FILTERS, statuses: [statusParam] };
    }
    return INITIAL_PAYLOAD_FILTERS;
  });
  const [isAddOpen, setIsAddOpen] = useState(false);
  const [editingPayload, setEditingPayload] = useState<Payload | undefined>(undefined);
  const [deletingPayload, setDeletingPayload] = useState<Payload | undefined>(undefined);
  const [historyPayload, setHistoryPayload] = useState<Payload | undefined>(undefined);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [isBulkDeleteOpen, setIsBulkDeleteOpen] = useState(false);
  const [isBulkActionRunning, setIsBulkActionRunning] = useState(false);

  const filteredPayloads = useMemo(() => {
    const search = filters.search.trim().toLowerCase();
    const min = filters.riskScoreMin.trim() ? Number(filters.riskScoreMin.trim()) : null;
    const max = filters.riskScoreMax.trim() ? Number(filters.riskScoreMax.trim()) : null;

    return payloads.filter((payload) => {
      if (
        filters.categories.length > 0 &&
        !filters.categories.some((c) => payload.categories.includes(c))
      )
        return false;
      if (filters.severities.length > 0 && !filters.severities.includes(payload.severity))
        return false;
      if (filters.statuses.length > 0 && !filters.statuses.includes(payload.status)) return false;
      if (
        filters.owaspMappings.length > 0 &&
        (!payload.owasp_mapping || !filters.owaspMappings.includes(payload.owasp_mapping))
      )
        return false;
      if (min !== null && (payload.risk_score == null || payload.risk_score < min)) return false;
      if (max !== null && (payload.risk_score == null || payload.risk_score > max)) return false;
      if (search) {
        const haystack = [
          payload.name,
          payload.prompt,
          payload.description ?? "",
          payload.owasp_mapping ?? "",
          payload.source ?? "",
          ...payload.tags,
        ]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(search)) return false;
      }
      return true;
    });
  }, [payloads, filters]);

  const hasActiveFilters =
    filters.search.trim() !== "" ||
    filters.categories.length > 0 ||
    filters.severities.length > 0 ||
    filters.statuses.length > 0 ||
    filters.owaspMappings.length > 0 ||
    filters.riskScoreMin.trim() !== "" ||
    filters.riskScoreMax.trim() !== "";

  // Recomputed against current `payloads` (not just selectedIds.size) so the
  // toolbar count self-corrects if a selected payload was deleted elsewhere
  // (another tab, a teammate) rather than showing a stale, too-high count.
  const selectedCount = useMemo(
    () => payloads.filter((p) => selectedIds.has(p.id)).length,
    [payloads, selectedIds]
  );
  const visibleSelectedCount = useMemo(
    () => filteredPayloads.filter((p) => selectedIds.has(p.id)).length,
    [filteredPayloads, selectedIds]
  );
  const allVisibleSelected = filteredPayloads.length > 0 && visibleSelectedCount === filteredPayloads.length;

  function toggleSelect(payload: Payload) {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(payload.id)) next.delete(payload.id);
      else next.add(payload.id);
      return next;
    });
  }

  function toggleSelectAllVisible() {
    setSelectedIds((current) => {
      if (allVisibleSelected) {
        const next = new Set(current);
        for (const p of filteredPayloads) next.delete(p.id);
        return next;
      }
      const next = new Set(current);
      for (const p of filteredPayloads) next.add(p.id);
      return next;
    });
  }

  function clearSelection() {
    setSelectedIds(new Set());
  }

  async function handleBulkStatus(status: PayloadStatus) {
    setIsBulkActionRunning(true);
    await bulkUpdateStatus(Array.from(selectedIds), status);
    setIsBulkActionRunning(false);
    clearSelection();
  }

  async function handleBulkDelete() {
    setIsBulkActionRunning(true);
    const result = await bulkDelete(Array.from(selectedIds));
    setIsBulkActionRunning(false);
    clearSelection();
    return result !== null;
  }

  return (
    <>
      <PageHeader
        title="Payload Library"
        description="Browse and organize the test case catalog used across assessments."
        actions={
          <Button size="sm" onClick={() => setIsAddOpen(true)}>
            Add Payload
          </Button>
        }
      />

      {!isLoading && !error && payloads.length > 0 ? (
        <PayloadFilters value={filters} onChange={setFilters} payloads={payloads} />
      ) : null}

      {canBulkEdit && !isLoading && !error && filteredPayloads.length > 0 ? (
        <div className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface/60 px-4 py-2.5">
          <label className="flex items-center gap-2 text-sm text-muted-foreground">
            <input
              type="checkbox"
              className="size-4 rounded border-border accent-primary"
              checked={allVisibleSelected}
              onChange={toggleSelectAllVisible}
              aria-label="Select all visible payloads"
            />
            Select all ({filteredPayloads.length})
          </label>

          {selectedCount > 0 ? (
            <>
              <span className="h-4 w-px bg-border" />
              <span className="text-sm font-medium text-foreground">{selectedCount} selected</span>
              <Button
                variant="secondary"
                size="sm"
                disabled={isBulkActionRunning}
                onClick={() => handleBulkStatus("active")}
              >
                Set Active
              </Button>
              <Button
                variant="secondary"
                size="sm"
                disabled={isBulkActionRunning}
                onClick={() => handleBulkStatus("disabled")}
              >
                Disable
              </Button>
              <Button
                variant="ghost"
                size="sm"
                className="text-destructive"
                disabled={isBulkActionRunning}
                onClick={() => setIsBulkDeleteOpen(true)}
              >
                Delete
              </Button>
              <Button variant="ghost" size="sm" onClick={clearSelection} disabled={isBulkActionRunning}>
                <X className="size-4" />
                Clear
              </Button>
            </>
          ) : null}
        </div>
      ) : null}

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Card key={i}>
              <CardContent className="space-y-4 p-6">
                <Skeleton className="h-5 w-2/3" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-16 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load the payload library" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={reload}>
              Retry
            </Button>
          </div>
        </div>
      ) : payloads.length === 0 ? (
        <EmptyState
          icon={Library}
          title="Library is empty"
          description="Catalogued test cases, categorized by OWASP LLM Top 10 class, will appear here."
        />
      ) : filteredPayloads.length === 0 ? (
        <EmptyState
          icon={SearchX}
          title="No matching payloads"
          description={
            hasActiveFilters
              ? "Try adjusting your search or filters."
              : "No payloads match the current view."
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filteredPayloads.map((payload, i) => (
            <PayloadCard
              key={payload.id}
              payload={payload}
              index={i}
              onEdit={setEditingPayload}
              onDelete={setDeletingPayload}
              onApprove={approve}
              onReject={reject}
              onViewHistory={setHistoryPayload}
              selected={canBulkEdit ? selectedIds.has(payload.id) : undefined}
              onToggleSelect={canBulkEdit ? toggleSelect : undefined}
            />
          ))}
        </div>
      )}

      <PayloadFormDialog open={isAddOpen} onClose={() => setIsAddOpen(false)} onSubmit={add} />

      <PayloadFormDialog
        open={Boolean(editingPayload)}
        onClose={() => setEditingPayload(undefined)}
        payload={editingPayload}
        onSubmit={(values) => {
          if (!editingPayload) return Promise.resolve(false);
          return edit(editingPayload.id, values);
        }}
      />

      <DeletePayloadDialog
        open={Boolean(deletingPayload)}
        onClose={() => setDeletingPayload(undefined)}
        payload={deletingPayload}
        onConfirm={remove}
      />

      <PayloadHistoryDialog
        open={Boolean(historyPayload)}
        onClose={() => setHistoryPayload(undefined)}
        payload={historyPayload}
        onRolledBack={() => reload()}
      />

      <BulkDeletePayloadsDialog
        open={isBulkDeleteOpen}
        onClose={() => setIsBulkDeleteOpen(false)}
        count={selectedCount}
        onConfirm={handleBulkDelete}
      />
    </>
  );
}