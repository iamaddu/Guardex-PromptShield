import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as payloadsApi from "@/features/payload-library/api/payloadsApi";
import type { Payload, PayloadVersion } from "@/features/payload-library/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

/**
 * Loads the version history for one payload (fetched lazily, only
 * while the History dialog for that payload is open) and exposes
 * `rollback(version)`. On a successful rollback the caller gets the
 * updated `Payload` back so it can patch its own list state -- this
 * hook doesn't own the payload list, just this one payload's history.
 */
export function usePayloadHistory(payloadId: string | undefined) {
  const [versions, setVersions] = useState<PayloadVersion[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rollingBackVersion, setRollingBackVersion] = useState<number | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    if (!payloadId) return;
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await payloadsApi.fetchPayloadVersions(payloadId);
      setVersions(items);
    } catch (err) {
      setError(messageFor(err, "Could not load version history."));
    } finally {
      setIsLoading(false);
    }
  }, [payloadId]);

  useEffect(() => {
    load();
  }, [load]);

  const rollback = useCallback(
    async (version: number): Promise<Payload | null> => {
      if (!payloadId) return null;
      setRollingBackVersion(version);
      try {
        const updated = await payloadsApi.rollbackPayload(payloadId, version);
        toast.success(`Rolled back to version ${version} (now v${updated.version}).`);
        await load();
        return updated;
      } catch (err) {
        toast.error(messageFor(err, "Could not roll back to that version."));
        return null;
      } finally {
        setRollingBackVersion(null);
      }
    },
    [payloadId, toast, load]
  );

  return { versions, isLoading, error, reload: load, rollback, rollingBackVersion };
}
