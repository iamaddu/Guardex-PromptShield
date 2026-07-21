import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as payloadsApi from "@/features/payload-library/api/payloadsApi";
import type {
  Payload,
  PayloadCreateInput,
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

  return { payloads, isLoading, error, reload: load, add, edit, remove };
}