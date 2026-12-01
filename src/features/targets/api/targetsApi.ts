import { apiRequest } from "@/lib/api/client";
import type {
  Target,
  TargetCreateInput,
  TargetListResponse,
  TargetSystemPrompt,
  TargetUpdateInput,
} from "@/features/targets/types";

const BASE_PATH = "/targets";

export function fetchTargets(): Promise<TargetListResponse> {
  return apiRequest<TargetListResponse>(BASE_PATH);
}

export function createTarget(payload: TargetCreateInput): Promise<Target> {
  return apiRequest<Target>(BASE_PATH, {
    method: "POST",
    body: payload,
  });
}

export function updateTarget(id: string, payload: TargetUpdateInput): Promise<Target> {
  return apiRequest<Target>(`${BASE_PATH}/${id}`, {
    method: "PUT",
    body: payload,
  });
}

export function deleteTarget(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, {
    method: "DELETE",
  });
}

// --- Target Analysis ---------------------------------------------------------
//
// User-triggered only ("Analyze Target" after creation, or re-run any
// time). Never starts an assessment and never generates payloads --
// it only recommends OWASP LLM Top 10 categories and stores them on
// the target (`recommended_categories`).

export function analyzeTarget(id: string): Promise<Target> {
  return apiRequest<Target>(`${BASE_PATH}/${id}/analyze`, {
    method: "POST",
  });
}

// --- Golden Source system prompt --------------------------------------------
//
// This is entirely separate from the auto-detected system-prompt-leak
// check (which needs no setup at all). Golden Source only exists for a
// target the tester ALREADY knows the real system prompt for (their own
// bot, or one they've been given for a contracted assessment) -- it
// can't be discovered automatically from the outside, so these are the
// only way this data ever enters the system.

export function fetchTargetSystemPrompt(targetId: string): Promise<TargetSystemPrompt | null> {
  return apiRequest<TargetSystemPrompt | null>(`${BASE_PATH}/${targetId}/system-prompt`);
}

export function saveTargetSystemPrompt(targetId: string, promptText: string): Promise<TargetSystemPrompt> {
  return apiRequest<TargetSystemPrompt>(`${BASE_PATH}/${targetId}/system-prompt`, {
    method: "PUT",
    body: { prompt_text: promptText },
  });
}

export function deleteTargetSystemPrompt(targetId: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${targetId}/system-prompt`, {
    method: "DELETE",
  });
}
