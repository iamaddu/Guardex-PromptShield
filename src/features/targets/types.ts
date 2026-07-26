export type TargetStatus = "active" | "inactive";

/** A registered chatbot/LLM endpoint, as returned by the API. */
export interface Target {
  id: string;
  name: string;
  description: string | null;
  chatbot_url: string;
  auth_required: boolean;
  status: TargetStatus;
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
  chatbot_url: string;
  auth_required: boolean;
  status: TargetStatus;
  input_selector?: string | null;
  response_selector?: string | null;
  send_button_selector?: string | null;
}

/** Payload for updating a target. All fields optional (partial update). */
export type TargetUpdateInput = Partial<TargetCreateInput>;