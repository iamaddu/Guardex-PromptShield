import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/lib/api/client";
import * as scanProfilesApi from "@/features/scan-profiles/api/scanProfilesApi";
import type { ScanProfile } from "@/features/scan-profiles/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

/**
 * Read-only: Scan Profiles have no create/update/delete surface (see
 * `app/api/routes/scan_profiles.py`) — this hook just loads the
 * current list, each with a live `payload_count`, for a Scan Profile
 * picker (e.g. on the Assessment creation form).
 */
export function useScanProfiles() {
  const [profiles, setProfiles] = useState<ScanProfile[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await scanProfilesApi.fetchScanProfiles();
      setProfiles(items);
    } catch (err) {
      setError(messageFor(err, "Could not load scan profiles."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return { profiles, isLoading, error, reload: load };
}