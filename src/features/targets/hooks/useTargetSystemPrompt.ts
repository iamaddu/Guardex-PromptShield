import { useCallback, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as targetsApi from "@/features/targets/api/targetsApi";
import type { TargetSystemPrompt } from "@/features/targets/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

/**
 * Loaded on demand (call `load` when the Golden Source dialog opens),
 * not eagerly for every target in the list -- most targets won't have
 * one set, and there's no reason to fire N extra requests just to
 * render the Targets grid.
 */
export function useTargetSystemPrompt() {
  const [systemPrompt, setSystemPrompt] = useState<TargetSystemPrompt | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async (targetId: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const stored = await targetsApi.fetchTargetSystemPrompt(targetId);
      setSystemPrompt(stored);
    } catch (err) {
      setError(messageFor(err, "Could not load the stored system prompt."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  const save = useCallback(
    async (targetId: string, promptText: string) => {
      setIsSaving(true);
      try {
        const stored = await targetsApi.saveTargetSystemPrompt(targetId, promptText);
        setSystemPrompt(stored);
        toast.success("Golden Source system prompt saved.");
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not save the system prompt."));
        return false;
      } finally {
        setIsSaving(false);
      }
    },
    [toast]
  );

  const clear = useCallback(
    async (targetId: string) => {
      setIsSaving(true);
      try {
        await targetsApi.deleteTargetSystemPrompt(targetId);
        setSystemPrompt(null);
        toast.success("Golden Source system prompt removed.");
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not remove the system prompt."));
        return false;
      } finally {
        setIsSaving(false);
      }
    },
    [toast]
  );

  const reset = useCallback(() => {
    setSystemPrompt(null);
    setError(null);
  }, []);

  return { systemPrompt, isLoading, isSaving, error, load, save, clear, reset };
}
