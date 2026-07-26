import { useMemo, useState } from "react";
import { Library, AlertTriangle, SearchX } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { usePayloads } from "@/features/payload-library/hooks/usePayloads";
import { PayloadCard } from "@/features/payload-library/components/PayloadCard";
import { PayloadFormDialog } from "@/features/payload-library/components/PayloadFormDialog";
import { DeletePayloadDialog } from "@/features/payload-library/components/DeletePayloadDialog";
import {
  PayloadFilters,
  type PayloadFiltersState,
} from "@/features/payload-library/components/PayloadFilters";
import type { Payload } from "@/features/payload-library/types";

const INITIAL_FILTERS: PayloadFiltersState = {
  search: "",
  category: "all",
  severity: "all",
};

export function PayloadLibraryPage() {
  const { payloads, isLoading, error, reload, add, edit, remove } = usePayloads();

  const [filters, setFilters] = useState<PayloadFiltersState>(INITIAL_FILTERS);
  const [isAddOpen, setIsAddOpen] = useState(false);
  const [editingPayload, setEditingPayload] = useState<Payload | undefined>(undefined);
  const [deletingPayload, setDeletingPayload] = useState<Payload | undefined>(undefined);

  const filteredPayloads = useMemo(() => {
    const search = filters.search.trim().toLowerCase();
    return payloads.filter((payload) => {
      if (filters.category !== "all" && !payload.categories.includes(filters.category)) return false;
      if (filters.severity !== "all" && payload.severity !== filters.severity) return false;
      if (search) {
        const haystack = [payload.name, payload.prompt, payload.description ?? "", ...payload.tags]
          .join(" ")
          .toLowerCase();
        if (!haystack.includes(search)) return false;
      }
      return true;
    });
  }, [payloads, filters]);

  const hasActiveFilters =
    filters.search.trim() !== "" || filters.category !== "all" || filters.severity !== "all";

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
        <PayloadFilters value={filters} onChange={setFilters} />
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
    </>
  );
}