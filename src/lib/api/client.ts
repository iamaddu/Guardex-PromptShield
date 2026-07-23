/**
 * Centralized API client.
 *
 * Every feature module (targets, and later assessments/reports/etc.)
 * should call through `apiRequest` instead of using `fetch` directly.
 * This is the one place that knows the backend base URL, attaches
 * headers, and normalizes error handling.
 */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

if (!API_BASE_URL) {
  // Fail loudly in dev rather than silently hitting a relative path.
  // eslint-disable-next-line no-console
  console.warn(
    "VITE_API_BASE_URL is not set. Copy .env.example to .env and set it " +
      "to your backend URL (e.g. http://localhost:8000)."
  );
}

/** Shape of the error envelope returned by the backend's global exception handlers. */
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

export interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
}

/**
 * Performs a JSON request against the FastAPI backend.
 *
 * - Prefixes `path` with `VITE_API_BASE_URL`.
 * - Serializes `body` as JSON automatically.
 * - Parses JSON responses; returns `undefined` for empty (e.g. 204) bodies.
 * - Throws `ApiError` (with the backend's error message) on non-2xx responses.
 */
export async function apiRequest<T>(path: string, options: ApiRequestOptions = {}): Promise<T> {
  const { body, headers, ...rest } = options;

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

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: resolvedHeaders,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(
      "Could not reach the PromptShield API. Is the backend running?",
      0
    );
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
