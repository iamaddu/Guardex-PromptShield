import type { LucideIcon } from "lucide-react";
import type { UserRole } from "@/features/auth/types";

/** A single entry in the primary sidebar navigation. */
export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
  /** Optional badge text, e.g. "New" or a count. Purely presentational. */
  badge?: string;
  /** If set, only shown to users whose role is in this list. Omit for everyone. */
  roles?: UserRole[];
}

/** Severity levels used across the UI for status/severity badges. */
export type Severity = "critical" | "high" | "medium" | "low" | "info";

/** Shape of a placeholder metric card on the dashboard. Static UI data only. */
export interface StatCardData {
  id: string;
  label: string;
  value: string;
  helpText?: string;
  icon: LucideIcon;
  trend?: "up" | "down" | "flat";
}
