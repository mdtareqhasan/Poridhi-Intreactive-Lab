/** Typed fetch wrapper (§10.3 error matrix: 401/404/409/429/422 → typed errors). */

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly body?: unknown,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

export const API_BASE = '/api';

// A GitHub import downloads an archive plus every image before it answers, which can
// run past a browser's patience; the default 5-minute cap keeps the fetch alive while
// the server works, and the shorter `callTimeout` turns the wait into a real message.
const SLOW_REQUEST_MS = 300_000;

function defaultSignal(): AbortSignal | undefined {
  return typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal
    ? AbortSignal.timeout(SLOW_REQUEST_MS)
    : undefined;
}

function isTimeout(error: unknown): boolean {
  return error instanceof DOMException && (error.name === 'TimeoutError' || error.name === 'AbortError');
}

async function parse(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path.startsWith('http') || path.startsWith('/ws') ? path : `${API_BASE}${path}`, {
      signal: init.signal ?? defaultSignal(),
      credentials: 'include',
      headers: init.body ? { 'content-type': 'application/json', ...(init.headers ?? {}) } : init.headers,
      ...init,
    });
  } catch (error) {
    if (isTimeout(error)) {
      throw new ApiError(504, 'The server took too long to answer — try again in a moment.');
    }
    throw error;
  }
  const body = await parse(res);
  if (!res.ok) {
    const message =
      typeof body === 'object' && body && 'detail' in body
        ? String((body as { detail: unknown }).detail)
        : `Request failed (${res.status})`;
    throw new ApiError(res.status, message, body);
  }
  return body as T;
}

export const api = {
  get: <T,>(path: string) => request<T>(path),
  postForm: async <T,>(path: string, form: FormData): Promise<T> => {
    const res = await fetch(path.startsWith('http') ? path : `${API_BASE}${path}`, {
      method: 'POST',
      credentials: 'include',
      body: form, // browser sets multipart boundary; never JSON-stringify
    });
    const body = await parse(res);
    if (!res.ok) {
      const message =
        typeof body === 'object' && body && 'detail' in body
          ? String((body as { detail: unknown }).detail)
          : `Request failed (${res.status})`;
      throw new ApiError(res.status, message, body);
    }
    return body as T;
  },
  post: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) }),
  put: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: 'PUT', body: body === undefined ? undefined : JSON.stringify(body) }),
  delete: <T,>(path: string) => request<T>(path, { method: 'DELETE' }),
};
