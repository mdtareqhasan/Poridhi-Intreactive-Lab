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
  const res = await fetch(path.startsWith('http') || path.startsWith('/ws') ? path : `${API_BASE}${path}`, {
    credentials: 'include',
    headers: init.body ? { 'content-type': 'application/json', ...(init.headers ?? {}) } : init.headers,
    ...init,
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
