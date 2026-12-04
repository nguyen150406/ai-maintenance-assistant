// Response bodies taken from the openapi.yaml examples (TurnStep, TurnBlocked) and contract fixtures.
import type { AssistantReply, SessionDetail, Turn } from "@/lib/api";

const slots = { category_id: "washer", brand_id: "samsung", model_id: null, error_code_id: null, symptom_ids: ["washer.no_spin"], confirmed: [] };

export const question: AssistantReply = {
  kind: "question",
  state: "DIAGNOSE",
  message: "Lồng giặt có bị lệch đồ về một bên không?",
  choices: [
    { id: "yes", label: "Có" },
    { id: "no", label: "Không" },
  ],
  citations: [],
  warnings: [],
  safety: { decision: "ALLOW", rule_ids: [] },
  slots,
  degraded: [],
};

export const step: AssistantReply = {
  kind: "step",
  state: "VERIFY",
  message: "Bước 1: Dừng máy, trải đều đồ trong lồng rồi chạy lại chế độ vắt [c1]. Đã khắc phục được chưa?",
  step: { step_id: "card:washer:no-spin/unbalanced_load/1", index: 1, total: 1, text: "Trải đều đồ.", safety_level: "safe", precautions: [], citation_ids: ["c1"] },
  choices: [
    { id: "resolved", label: "Đã khắc phục" },
    { id: "not_resolved", label: "Chưa được" },
  ],
  citations: [
    {
      citation_id: "c1",
      section_id: "src:samsung-vn-laundry-support#s0002",
      document_id: "src:samsung-vn-laundry-support",
      title: "Samsung VN laundry troubleshooting",
      heading_path: ["Máy giặt không vắt"],
      url: "https://www.samsung.com/vn/support/",
      source_type: "official_support_article",
      trust_level: "high",
    },
  ],
  warnings: [{ rule_id: "SAF-MOV-001", hazard: "moving_parts", message: "Chờ lồng dừng hẳn trước khi mở cửa." }],
  safety: { decision: "ALLOW_WITH_WARNING", rule_ids: ["SAF-MOV-001"] },
  slots,
  degraded: [],
};

export const blocked: AssistantReply = {
  kind: "blocked",
  state: "BLOCKED",
  message: "Ngắt cầu dao ngay, không chạm vào ổ cắm.",
  citations: [],
  warnings: [{ rule_id: "SAF-ELEC-001", hazard: "electrical", message: "Nguy cơ chập điện, cháy nổ." }],
  safety: { decision: "BLOCK", rule_ids: ["SAF-ELEC-001"] },
  slots: { ...slots, symptom_ids: [] },
  escalation: { reason: "safety_block" },
  degraded: [],
};

export const turn = (seq: number, input: Turn["input"], reply: AssistantReply): Turn => ({
  turn_id: `00000000-0000-4000-8000-00000000000${seq}`,
  seq,
  created_at: "2026-12-04T09:00:00Z",
  input,
  reply,
});

export const session = (turns: Turn[]): SessionDetail => ({
  session_id: "6b1f3c2e-2a4d-4f0e-9c1b-7d2e8a9f0b11",
  title: "Máy giặt Samsung · không vắt",
  state: turns.at(-1)?.reply.state ?? "IDENTIFY",
  slots,
  created_at: "2026-12-04T09:00:00Z",
  updated_at: "2026-12-04T09:00:00Z",
  closed_at: null,
  turns,
});

/** Stubs global fetch: `routes` maps "METHOD /path" (after /api/v1) to a JSON body or [status, body]. */
export function stubApi(routes: Record<string, unknown>) {
  const calls: { method: string; path: string; body: unknown }[] = [];
  vi.stubGlobal("fetch", async (req: Request) => {
    const path = new URL(req.url).pathname.replace("/api/v1", "");
    const key = `${req.method} ${path}`;
    const isJson = req.headers.get("content-type")?.includes("json");
    calls.push({ method: req.method, path, body: isJson ? await req.json() : null });
    if (!(key in routes)) return new Response(JSON.stringify({ code: "not_found", message: "Không tìm thấy." }), { status: 404 });
    const value = routes[key];
    const [status, body] = Array.isArray(value) && typeof value[0] === "number" ? value : [200, value];
    return new Response(JSON.stringify(body), { status: status as number, headers: { "Content-Type": "application/json" } });
  });
  return calls;
}
