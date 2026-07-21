import { useEffect, useState } from "react";
import { fetchTargets } from "@/features/targets/api/targetsApi";
import { fetchPayloads } from "@/features/payload-library/api/payloadsApi";
import type { Target } from "@/features/targets/types";
import type { Payload } from "@/features/payload-library/types";

/**
 * Loads the reference data needed to build an assessment — the list
 * of Targets to choose one from, and the list of Payloads to choose
 * many from. Read-only: reuses the existing Targets/Payload Library
 * API modules directly rather than duplicating fetch logic.
 */
export function useAssessmentFormOptions(enabled: boolean) {
  const [targets, setTargets] = useState<Target[]>([]);
  const [payloads, setPayloads] = useState<Payload[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;

    setIsLoading(true);
    setError(null);
    Promise.all([fetchTargets(), fetchPayloads()])
      .then(([targetsRes, payloadsRes]) => {
        if (cancelled) return;
        setTargets(targetsRes.items);
        setPayloads(payloadsRes.items);
      })
      .catch(() => {
        if (cancelled) return;
        setError("Could not load targets and payloads.");
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [enabled]);

  return { targets, payloads, isLoading, error };
}