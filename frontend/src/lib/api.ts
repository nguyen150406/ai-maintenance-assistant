// Typed API client generated from docs/03-api/openapi.yaml (`npm run gen:api`, ADR-0003).
import createClient from "openapi-fetch";
import type { components, paths } from "./api-schema";

export type Schemas = components["schemas"];
export type Slots = Schemas["Slots"];
export type SlotsPatch = Schemas["SlotsPatch"];
export type Turn = Schemas["Turn"];
export type AssistantReply = Schemas["AssistantReply"];
export type SessionSummary = Schemas["SessionSummary"];
export type SessionDetail = Schemas["SessionDetail"];
export type OcrResult = Schemas["OcrResult"];
export type Upload = Schemas["Upload"];
export type WorkOrder = Schemas["WorkOrder"];
export type EscalationSummary = Schemas["EscalationSummary"];
export type User = Schemas["User"];
type ErrorBody = Schemas["Error"];

const origin = typeof window === "undefined" ? "http://localhost" : window.location.origin;

export const api = createClient<paths>({
  baseUrl: `${origin}/api/v1`, // same origin: next.config.ts proxies it
  credentials: "include",
  fetch: (request) => globalThis.fetch(request), // late-bound so tests can stub fetch
});

// Against the Prism mock there is no real login: any `ama_session` cookie passes its security check.
if (process.env.NEXT_PUBLIC_API_MOCK === "1" && typeof document !== "undefined") {
  document.cookie = "ama_session=mock; path=/";
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

/** Sent on window when the server no longer knows the user; the Shell then asks them to sign in again. */
export const SIGNED_OUT = "ama-signed-out";

/** Throws ApiError with a message the user can read, unless the call succeeded: the backend's own Vietnamese
 *  message, or ours when there was no answer (status 0) or the answer did not come from the backend. */
export async function ok<T>(call: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const { data, error, response } = await call.catch((): never => {
    throw new ApiError(0, "network", navigator.onLine ? "Không kết nối được máy chủ. Hãy kiểm tra mạng rồi thử lại." : "Máy của bạn đang mất mạng. Hãy thử lại khi có mạng.");
  });
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new Event(SIGNED_OUT));
    const body = (error ?? {}) as Partial<ErrorBody>;
    throw new ApiError(response.status, body.code ?? "internal_error", body.message ?? "Máy chủ đang gặp sự cố. Hãy thử lại sau ít phút.");
  }
  return data as T;
}

/** Every item of a paged list, 50 at a time.
 *  ponytail: loads all pages and filters on the client; add search to the API when a list reaches several hundred. */
export async function allPages<T>(get: (query: { page: number; page_size: number }) => Promise<{ items: T[]; total: number }>): Promise<T[]> {
  const all: T[] = [];
  for (let page = 1; ; page++) {
    const p = await get({ page, page_size: 50 });
    all.push(...p.items);
    if (p.items.length === 0 || all.length >= p.total) return all;
  }
}
