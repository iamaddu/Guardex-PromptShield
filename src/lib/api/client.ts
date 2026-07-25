/**
 * Centralized API client.
 *
 * Every feature module should call through `apiRequest` instead of
 * using `fetch` directly. This is the one place that knows the
 * backend base URL, attaches headers (including the auth token), and
 * normalizes error handling.
 */

const API_BASE_URL = "http://localhost:8000/api/v1";
console.log("BASE URL =", API_BASE_URL);
if (!API_BASE_URL) {
  // eslint-disable-next-line no-console
  console.warn(
    "VITE_API_BASE_URL is not set. Copy .env.example to .env and set it " +
      "to your backend URL (e.g. http://localhost:8000)."
  );
}

interface ApiErrorBody {
  status?: string;
  detail?: string | { msg?: string }[] | Record<string, unknown>;
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function extractErrorMessage(body: ApiErrorBody | undefined, fallback: string): string {
  if (!body?.detail) return fallback;
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) {
    const first = body.detail[0];
    if (first && typeof first === "object" && "msg" in first && first.msg) {
      return String(first.msg);
    }
  }
  return fallback;
}

// --- Auth token wiring ---
// AuthContext calls setAuthToken()/clearAuthToken() on login/logout.
// Kept here (rather than importing AuthContext into this module) to
// avoid a circular import between the API client and the feature
// that consumes it.
const AUTH_TOKEN_STORAGE_KEY = "promptshield_token";
let authToken: string | null = localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
let onUnauthorized: (() => void) | null = null;

export function setAuthToken(token: string): void {
  authToken = token;
  localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
}

export function clearAuthToken(): void {
  authToken = null;
  localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
}

export function getAuthToken(): string | null {
  return authToken;
}

export function setUnauthorizedHandler(handler: () => void): void {
  onUnauthorized = handler;
}

export interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** Skip attaching the Authorization header (used for /auth/login and /auth/register). */
  skipAuth?: boolean;
}

/**
 * Performs a JSON request against the FastAPI backend.
 *
 * - Prefixes `path` with `VITE_API_BASE_URL`.
 * - Attaches `Authorization: Bearer <token>` automatically unless `skipAuth` is set.
 * - Serializes `body` as JSON automatically.
 * - Parses JSON responses; returns `undefined` for empty (e.g. 204) bodies.
 * - Throws `ApiError` (with the backend's error message) on non-2xx responses,
 *   and clears the stored token + notifies the app on 401.
 */
export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { body, headers, skipAuth, ...rest } = options;

  const resolvedHeaders = new Headers({
    "Content-Type": "application/json",
  });

  if (!skipAuth && authToken) {
    resolvedHeaders.set("Authorization", `Bearer ${authToken}`);
  }

  if (headers) {
    if (headers instanceof Headers) {
      headers.forEach((value, key) => resolvedHeaders.set(key, value));
    } else if (Array.isArray(headers)) {
      headers.forEach(([key, value]) => resolvedHeaders.set(key, value));
    } else {
      Object.entries(headers).forEach(([key, value]) => resolvedHeaders.set(key, String(value)));
    }
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: resolvedHeaders,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Could not reach the PromptShield API. Is the backend running?", 0);
  }

  if (response.status === 401 && !skipAuth) {
    onUnauthorized?.();
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const data = text ? (JSON.parse(text) as ApiErrorBody & T) : undefined;

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(data, `Request failed with status ${response.status}.`),
      response.status
    );
  }

  return data as T;
}