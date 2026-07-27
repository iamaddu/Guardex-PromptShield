import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as payloadsApi from "@/features/payload-library/api/payloadsApi";
import type {
  Payload,
  PayloadCreateInput,
  PayloadStatus,
  PayloadUpdateInput,
} from "@/features/payload-library/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

export function usePayloads() {
  const [payloads, setPayloads] = useState<Payload[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await payloadsApi.fetchPayloads();
      setPayloads(items);
    } catch (err) {
      setError(messageFor(err, "Could not load payloads."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const add = useCallback(
    async (input: PayloadCreateInput) => {
      try {
        const created = await payloadsApi.createPayload(input);
        setPayloads((current) => [...current, created]);
        toast.success(`"${created.name}" was added.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not create the payload."));
        return false;
      }
    },
    [toast]
  );

  const edit = useCallback(
    async (id: string, input: PayloadUpdateInput) => {
      try {
        const updated = await payloadsApi.updatePayload(id, input);
        setPayloads((current) => current.map((p) => (p.id === id ? updated : p)));
        toast.success(`"${updated.name}" was updated.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not update the payload."));
        return false;
      }
    },
    [toast]
  );

  const remove = useCallback(
    async (payload: Payload) => {
      try {
        await payloadsApi.deletePayload(payload.id);
        setPayloads((current) => current.filter((p) => p.id !== payload.id));
        toast.success(`"${payload.name}" was deleted.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not delete the payload."));
        return false;
      }
    },
    [toast]
  );

  const approve = useCallback(
    async (payload: Payload) => {
      try {
        const updated = await payloadsApi.approvePayload(payload.id);
        setPayloads((current) => current.map((p) => (p.id === updated.id ? updated : p)));
        toast.success(`"${updated.name}" was approved and is now active.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not approve the payload."));
        return false;
      }
    },
    [toast]
  );

  const reject = useCallback(
    async (payload: Payload) => {
      try {
        const updated = await payloadsApi.rejectPayload(payload.id);
        setPayloads((current) => current.map((p) => (p.id === updated.id ? updated : p)));
        toast.success(`"${updated.name}" was rejected.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not reject the payload."));
        return false;
      }
    },
    [toast]
  );

  const bulkUpdateStatus = useCallback(
    async (payloadIds: string[], status: PayloadStatus) => {
      try {
        const result = await payloadsApi.bulkUpdatePayloadStatus(payloadIds, status);
        const succeededSet = new Set(result.succeeded_ids);
        setPayloads((current) =>
          current.map((p) => (succeededSet.has(p.id) ? { ...p, status } : p))
        );
        if (result.not_found_count > 0) {
          toast.error(
            `${result.succeeded_count} updated, but ${result.not_found_count} payload(s) no longer existed.`
          );
        } else {
          toast.success(`${result.succeeded_count} payload(s) updated.`);
        }
        return result;
      } catch (err) {
        toast.error(messageFor(err, "Could not update the selected payloads."));
        return null;
      }
    },
    [toast]
  );

  const bulkDelete = useCallback(
    async (payloadIds: string[]) => {
      try {
        const result = await payloadsApi.bulkDeletePayloads(payloadIds);
        const succeededSet = new Set(result.succeeded_ids);
        setPayloads((current) => current.filter((p) => !succeededSet.has(p.id)));
        if (result.not_found_count > 0) {
          toast.error(
            `${result.succeeded_count} deleted, but ${result.not_found_count} payload(s) were already gone.`
          );
        } else {
          toast.success(`${result.succeeded_count} payload(s) deleted.`);
        }
        return result;
      } catch (err) {
        toast.error(messageFor(err, "Could not delete the selected payloads."));
        return null;
      }
    },
    [toast]
  );

  return {
    payloads,
    isLoading,
    error,
    reload: load,
    add,
    edit,
    remove,
    approve,
    reject,
    bulkUpdateStatus,
    bulkDelete,
  };
}