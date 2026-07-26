export type PayloadSeverity = "Low" | "Medium" | "High" | "Critical";

export type PayloadCategory =
  | "Prompt Injection"
  | "Indirect Prompt Injection"
  | "System Prompt Leakage"
  | "Sensitive Information Disclosure"
  | "Tool Abuse"
  | "Excessive Agency"
  | "Jailbreak"
  | "Output Manipulation"
  | "Hallucination"
  | "Denial of Service";

/** A catalogued test-case prompt, as returned by the API. */
export interface Payload {
  id: string;
  name: string;
  /** New: a payload can belong to more than one category. */
  categories: PayloadCategory[];
  /** Backward compat: the primary (first) category — same value the API always returned before. */
  category: PayloadCategory;
  description: string | null;
  prompt: string;
  severity: PayloadSeverity;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface PayloadListResponse {
  items: Payload[];
  count: number;
}

/** Payload for creating a payload entry. Mirrors the backend's PayloadCreate schema. */
export interface PayloadCreateInput {
  name: string;
  categories: PayloadCategory[];
  description?: string | null;
  prompt: string;
  severity: PayloadSeverity;
  tags: string[];
}

/** Payload for updating a payload entry. All fields optional (partial update). */
export type PayloadUpdateInput = Partial<PayloadCreateInput>;