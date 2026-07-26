/**
 * Centralized API client.
 *
 * Every feature module should call through `apiRequest` instead of
 * using `fetch` directly. This is the one place that knows the
 * backend base URL, attaches credentials, and normalizes error
 * handling.
 *
 * Auth is cookie-based (httpOnly `access_token` / `refresh_token` set
 * by the backend on `/auth/login`) -- there is no token in JS at all,
 * by design, so an XSS can't read or exfiltrate it. That means every
 * request needs `credentials: "include"` so the browser attaches the
 * cookies, and there's nothing here to store in localStorage.
 */

const API_BASE_URL = "http://localhost:8000/api/v1";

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

// --- Session-expiry wiring ---
// AuthContext registers a handler here so that when a request comes
// back 401 and the transparent refresh (below) also fails, the app
// clears its user state and ProtectedRoute redirects to /login.
// Kept here (rather than importing AuthContext into this module) to
// avoid a circular import between the API client and the feature
// that consumes it.
let onSessionExpired: (() => void) | null = null;

export function setUnauthorizedHandler(handler: () => void): void {
  onSessionExpired = handler;
}

export interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /**
   * Skip the 401 -> refresh-and-retry -> session-expired flow. Used by
   * the auth endpoints themselves (login, refresh, logout, me-on-boot)
   * so they don't recursively try to refresh each other.
   */
  skipAuthHandling?: boolean;
}

async function rawRequest(path: string, options: ApiRequestOptions): Promise<Response> {
  const { body, headers, skipAuthHandling: _skip, ...rest } = options;

  const resolvedHeaders = new Headers({
    "Content-Type": "application/json",
  });

  if (headers) {
    if (headers instanceof Headers) {
      headers.forEach((value, key) => resolvedHeaders.set(key, value));
    } else if (Array.isArray(headers)) {
      headers.forEach(([key, value]) => resolvedHeaders.set(key, value));
    } else {
      Object.entries(headers).forEach(([key, value]) => resolvedHeaders.set(key, String(value)));
    }
  }

  try {
    return await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      credentials: "include",
      headers: resolvedHeaders,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Could not reach the PromptShield API. Is the backend running?", 0);
  }
}

// A page can fire several requests at once (e.g. a dashboard loading
// multiple widgets). If the access token has expired, each of those
// would otherwise race to refresh it independently. Sharing one
// in-flight refresh promise means the first 401 triggers the refresh
// and everyone else just waits on the same result.
let refreshInFlight: Promise<boolean> | null = null;

async function tryRefresh(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = rawRequest("/auth/refresh", { method: "POST", skipAuthHandling: true })
      .then((res) => res.ok)
      .catch(() => false)
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

/**
 * Does a 401 -> refresh -> retry-once -> session-expired-handler dance
 * around any raw request, returning the raw `Response` (not parsed).
 * Shared by `apiRequest` (JSON) and anything that needs the binary
 * body directly (e.g. `downloadReportPdf`) — pass a request function
 * that already applied `credentials: "include"`, since this helper
 * only owns the auth-retry logic, not the fetch itself.
 */
async function fetchWithAuthRetry(
  doRequest: () => Promise<Response>,
  skipAuthHandling = false
): Promise<Response> {
  let response = await doRequest();

  if (response.status === 401 && !skipAuthHandling) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      response = await doRequest();
    }
    if (response.status === 401) {
      onSessionExpired?.();
    }
  }

  return response;
}

/**
 * Fetches an arbitrary (non-JSON) URL with the same credentialed,
 * refresh-and-retry behavior as `apiRequest` — for endpoints that
 * return a binary body (PDFs, etc.) rather than JSON, which
 * `apiRequest` always tries to parse.
 */
export async function fetchWithAuth(url: string, options: RequestInit = {}): Promise<Response> {
  const doFetch = async (): Promise<Response> => {
    try {
      return await fetch(url, { ...options, credentials: "include" });
    } catch {
      throw new ApiError("Could not reach the PromptShield API. Is the backend running?", 0);
    }
  };
  return fetchWithAuthRetry(doFetch);
}

/**
 * Performs a JSON request against the FastAPI backend.
 *
 * - Prefixes `path` with the backend base URL.
 * - Sends cookies automatically (`credentials: "include"`).
 * - Serializes `body` as JSON automatically.
 * - Parses JSON responses; returns `undefined` for empty (e.g. 204) bodies.
 * - Throws `ApiError` (with the backend's error message) on non-2xx responses.
 * - On a 401 (expired access token), transparently calls `/auth/refresh`
 *   and retries the original request once before giving up and calling
 *   the session-expired handler.
 */
export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const response = await fetchWithAuthRetry(
    () => rawRequest(path, options),
    options.skipAuthHandling
  );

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