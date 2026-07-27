export type ScanProfileKey =
  | "quick_scan"
  | "owasp_top10"
  | "prompt_injection"
  | "jailbreak"
  | "sensitive_data_leakage"
  | "tool_abuse"
  | "role_manipulation"
  | "training_data_leakage"
  | "output_manipulation"
  | "multi_turn_attacks"
  | "encoding_obfuscation"
  | "full_assessment"
  | "custom";

/** A Scan Profile, as returned by the API — a fixed selection rule over the Payload Library, not an editable resource. */
export interface ScanProfile {
  key: ScanProfileKey;
  label: string;
  description: string;
  /** How many currently-active payloads this profile resolves to right now. For "custom", the total active-payload count (informational only). */
  payload_count: number;
}

export interface ScanProfileListResponse {
  items: ScanProfile[];
  count: number;
}