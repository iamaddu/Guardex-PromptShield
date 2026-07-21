import type { LucideIcon } from "lucide-react";

/** A single entry in the primary sidebar navigation. */
export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
  /** Optional badge text, e.g. "New" or a count. Purely presentational. */
  badge?: string;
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
