import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as targetsApi from "@/features/targets/api/targetsApi";
import type { Target, TargetCreateInput, TargetUpdateInput } from "@/features/targets/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

export function useTargets() {
  const [targets, setTargets] = useState<Target[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await targetsApi.fetchTargets();
      setTargets(items);
    } catch (err) {
      setError(messageFor(err, "Could not load targets."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const add = useCallback(
    async (input: TargetCreateInput) => {
      try {
        const created = await targetsApi.createTarget(input);
        setTargets((current) => [...current, created]);
        toast.success(`"${created.name}" was added.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not create the target."));
        return false;
      }
    },
    [toast]
  );

  const edit = useCallback(
    async (id: string, input: TargetUpdateInput) => {
      try {
        const updated = await targetsApi.updateTarget(id, input);
        setTargets((current) => current.map((t) => (t.id === id ? updated : t)));
        toast.success(`"${updated.name}" was updated.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not update the target."));
        return false;
      }
    },
    [toast]
  );

  const remove = useCallback(
    async (target: Target) => {
      try {
        await targetsApi.deleteTarget(target.id);
        setTargets((current) => current.filter((t) => t.id !== target.id));
        toast.success(`"${target.name}" was deleted.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not delete the target."));
        return false;
      }
    },
    [toast]
  );

  return { targets, isLoading, error, reload: load, add, edit, remove };
}
