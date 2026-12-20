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

/** Throws ApiError (Vietnamese `message` from the backend) unless the call succeeded. */
export async function ok<T>(call: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const { data, error, response } = await call;
  if (!response.ok) {
    const body = (error ?? {}) as Partial<ErrorBody>;
    throw new ApiError(response.status, body.code ?? "internal_error", body.message ?? "Đã có lỗi xảy ra.");
  }
  return data as T;
}
