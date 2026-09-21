import { cookies } from "next/headers";

import { AUTH_COOKIES, BACKEND_URL } from "@/lib/config";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/**
 * Server-side fetch to FastAPI, used from Server Components / Route Handlers.
 * The browser never talks to FastAPI directly or sees the JWT — it stays in an
 * httpOnly cookie set by the /api/auth/* route handlers (BFF pattern), which keeps
 * the token out of reach of any XSS in client-side code.
 */
export async function serverApiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const accessToken = cookies().get(AUTH_COOKIES.access)?.value;

  const res = await fetch(`${BACKEND_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      ...init?.headers,
    },
    cache: "no-store",
  });

  if (!res.ok) {
    const body = await res.text();
    throw new ApiError(res.status, body || res.statusText);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

/** FastAPI error bodies are JSON (`{"detail": "..."}` or `{"detail": [...]}`) — parse
 * ApiError.message back into an object so route handlers can forward it as-is. */
export function parseBackendError(message: string): { detail: unknown } {
  try {
    const parsed = JSON.parse(message);
    if (typeof parsed === "object" && parsed !== null && "detail" in parsed) return parsed;
  } catch {
    // not JSON — fall through
  }
  return { detail: message };
}
