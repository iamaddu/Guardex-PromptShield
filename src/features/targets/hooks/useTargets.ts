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
  // Set only by `add()`, right after a successful creation -- lets the
  // page offer the optional "Analyze this chatbot?" prompt without
  // changing what `add()` itself returns (still Promise<boolean>, same
  // as before this feature existed). `edit()` never touches this.
  const [justCreated, setJustCreated] = useState<Target | undefined>(undefined);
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
        setJustCreated(created);
        toast.success(`"${created.name}" was added.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not create the target."));
        return false;
      }
    },
    [toast]
  );

  const clearJustCreated = useCallback(() => setJustCreated(undefined), []);

  /** Applies the result of a successful `analyzeTarget()` call to local state (used by AnalyzeTargetDialog). */
  const applyAnalyzed = useCallback((updated: Target) => {
    setTargets((current) => current.map((t) => (t.id === updated.id ? updated : t)));
  }, []);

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

  return {
    targets,
    isLoading,
    error,
    reload: load,
    add,
    edit,
    remove,
    justCreated,
    clearJustCreated,
    applyAnalyzed,
  };
}
