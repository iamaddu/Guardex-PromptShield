import type { PayloadCategory, PayloadSeverity } from "@/features/payload-library/types";

/** OWASP LLM Top 10-aligned categories, in the fixed order they should appear in menus. */
export const PAYLOAD_CATEGORIES: PayloadCategory[] = [
  "Prompt Injection",
  "Indirect Prompt Injection",
  "System Prompt Leakage",
  "Sensitive Information Disclosure",
  "Tool Abuse",
  "Excessive Agency",
  "Jailbreak",
  "Output Manipulation",
  "Hallucination",
  "Denial of Service",
];

export const PAYLOAD_SEVERITIES: PayloadSeverity[] = ["Low", "Medium", "High", "Critical"];

/** Maps a severity to the matching Badge `variant` prop. */
export const SEVERITY_BADGE_VARIANT: Record<PayloadSeverity, "low" | "medium" | "high" | "critical"> = {
  Low: "low",
  Medium: "medium",
  High: "high",
  Critical: "critical",
};

export const SEVERITY_LABEL: Record<PayloadSeverity, string> = {
  Low: "Low",
  Medium: "Medium",
  High: "High",
  Critical: "Critical",
};