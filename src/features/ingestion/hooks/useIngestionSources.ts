import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as ingestionApi from "@/features/ingestion/api/ingestionApi";
import type { ExternalSource } from "@/features/ingestion/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

/**
 * Loads the external source roadmap (each with its most recent run)
 * and exposes `sync(key)` to trigger an on-demand sync -- there's no
 * background/scheduled sync anywhere in this app, every run is
 * initiated here. `syncingKey` tracks which single source (if any) is
 * mid-sync, so the UI can disable just that source's button rather
 * than the whole list.
 */
export function useIngestionSources() {
  const [sources, setSources] = useState<ExternalSource[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [syncingKey, setSyncingKey] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await ingestionApi.fetchExternalSources();
      setSources(items);
    } catch (err) {
      setError(messageFor(err, "Could not load external sources."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const sync = useCallback(
    async (source: ExternalSource) => {
      setSyncingKey(source.key);
      try {
        const run = await ingestionApi.syncSource(source.key);
        if (run.status === "success") {
          toast.success(
            `${source.label}: ${run.created_count} new payload${run.created_count === 1 ? "" : "s"} added for review (${run.duplicate_count} already known).`
          );
        } else {
          toast.error(`${source.label} sync failed: ${run.error_message ?? "Unknown error."}`);
        }
        await load();
        return run;
      } catch (err) {
        toast.error(messageFor(err, `Could not sync ${source.label}.`));
        return null;
      } finally {
        setSyncingKey(null);
      }
    },
    [toast, load]
  );

  return { sources, isLoading, error, reload: load, sync, syncingKey };
}
