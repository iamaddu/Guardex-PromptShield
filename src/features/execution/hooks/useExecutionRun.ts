import { useCallback, useEffect, useRef, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as executionsApi from "@/features/execution/api/executionsApi";
import type { Execution } from "@/features/execution/types";

const POLL_INTERVAL_MS = 700;

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

/**
 * Starts a real, Playwright-driven execution for one assessment and polls
 * `GET /api/v1/executions/{id}` until it settles (Completed/Failed),
 * exposing live progress along the way.
 *
 * `onSettled` is called once when the run finishes — callers use it to
 * refresh the assessment list so the updated status/risk_score/findings_count
 * (written by the backend when the run completes) show up.
 */
export function useExecutionRun(onSettled?: () => void) {
  const [execution, setExecution] = useState<Execution | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const toast = useToast();
  const intervalRef = useRef<number | null>(null);

  const stopPolling = useCallback(() => {
    if (intervalRef.current !== null) {
      window.clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  useEffect(() => stopPolling, [stopPolling]);

  const start = useCallback(
    async (assessmentId: string) => {
      setIsStarting(true);
      try {
        const created = await executionsApi.startExecution(assessmentId);
        setExecution({ ...created, results: [] });
        toast.success("Execution started.");

        stopPolling();
        intervalRef.current = window.setInterval(async () => {
          try {
            const latest = await executionsApi.fetchExecution(created.id);
            setExecution(latest);
            if (latest.status === "Completed" || latest.status === "Failed") {
              stopPolling();
              onSettled?.();
              if (latest.status === "Completed") {
                toast.success("Execution completed.");
              } else {
                toast.error("Execution failed.");
              }
            }
          } catch {
            // Transient poll failure — try again on the next tick.
          }
        }, POLL_INTERVAL_MS);

        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not start the execution."));
        return false;
      } finally {
        setIsStarting(false);
      }
    },
    [onSettled, stopPolling, toast]
  );

  return { execution, isStarting, start };
}