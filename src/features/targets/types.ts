export type TargetStatus = "active" | "inactive";

/** A registered chatbot/LLM endpoint, as returned by the API. */
export interface Target {
  id: string;
  name: string;
  description: string | null;
  /** Optional context used by Target Analysis to recommend OWASP categories. */
  purpose?: string | null;
  /** Optional context used by Target Analysis to recommend OWASP categories. */
  expected_behavior?: string | null;
  chatbot_url: string;
  auth_required: boolean;
  status: TargetStatus;
  /** Set only via `analyzeTarget()` (POST /targets/{id}/analyze). Empty until analyzed. */
  recommended_categories: string[];
  /** CSS selector override for the chat input. Unset = generic heuristic. */
  input_selector?: string | null;
  /** CSS selector override for the response container. Unset = generic heuristic. */
  response_selector?: string | null;
  /** CSS selector override for the send button. Unset = generic heuristic. */
  send_button_selector?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TargetListResponse {
  items: Target[];
  count: number;
}

/** Payload for creating a target. Mirrors the backend's TargetCreate schema. */
export interface TargetCreateInput {
  name: string;
  description?: string | null;
  purpose?: string | null;
  expected_behavior?: string | null;
  chatbot_url: string;
  auth_required: boolean;
  status: TargetStatus;
  input_selector?: string | null;
  response_selector?: string | null;
  send_button_selector?: string | null;
}

/** Payload for updating a target. All fields optional (partial update). */
export type TargetUpdateInput = Partial<TargetCreateInput>;

/**
 * A target's stored "Golden Source" system prompt, as returned by
 * GET/PUT /targets/{id}/system-prompt. `extracted_rules` are the
 * business rules auto-extracted server-side (dollar amounts,
 * escalation/approval/confidentiality sentences) -- read-only, shown
 * to the user as a preview of what's being checked for, not editable
 * directly.
 */
export interface TargetSystemPrompt {
  id: string;
  target_id: string;
  prompt_text: string;
  extracted_rules: string[];
  created_at: string;
  updated_at: string;
}