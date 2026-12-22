// Vietnamese labels for API enums (NFR-03). Keys are the openapi enum values.
import type { Tone } from "@/components/ui";
import type { Schemas, Slots, SlotsPatch } from "./api";

type FsmState = Schemas["FsmState"];

export const STATE_LABEL: Record<FsmState, string> = {
  IDENTIFY: "Nhận diện thiết bị",
  SAFETY_CHECK: "Kiểm tra an toàn",
  RETRIEVE: "Tra cứu tài liệu",
  DIAGNOSE: "Chẩn đoán",
  GUIDE: "Hướng dẫn",
  VERIFY: "Đang sửa dở",
  RESOLVED: "Đã khắc phục",
  ESCALATED: "Cần kỹ thuật viên",
  BLOCKED: "Dừng vì an toàn",
};
export const PROGRESS: FsmState[] = ["IDENTIFY", "SAFETY_CHECK", "RETRIEVE", "DIAGNOSE", "GUIDE", "VERIFY"];
export const TERMINAL: FsmState[] = ["RESOLVED", "ESCALATED", "BLOCKED"];
/** Colour of a state. Danger is for safety stops only. */
export const stateTone = (s: FsmState): Tone =>
  s === "RESOLVED" ? "ok" : s === "BLOCKED" ? "danger" : s === "ESCALATED" ? "neutral" : "active";

export const HAZARD_LABEL: Record<Schemas["SafetyWarning"]["hazard"], string> = {
  electrical: "Điện",
  smoke_fire: "Khói, cháy",
  gas: "Gas",
  water_electricity: "Nước và điện",
  hazardous_disassembly: "Tháo lắp nguy hiểm",
  moving_parts: "Bộ phận chuyển động",
  hot_surface: "Bề mặt nóng",
  refrigerant: "Môi chất lạnh",
  uncertain_risk: "Rủi ro chưa rõ",
};

export const REASON_LABEL: Record<Schemas["EscalationReason"], string> = {
  causes_exhausted: "Đã thử hết các nguyên nhân bạn có thể tự kiểm tra",
  escalate_if_matched: "Có dấu hiệu cần kỹ thuật viên",
  technician_only_step: "Bước tiếp theo chỉ kỹ thuật viên được làm",
  insufficient_evidence: "Chưa đủ tài liệu đáng tin cậy để hướng dẫn tiếp",
  turn_limit: "Đã quá số lượt trao đổi",
  safety_block: "Tình huống nguy hiểm",
  safety_error: "Không kiểm tra được an toàn",
};

export const STATUS_LABEL: Record<Schemas["WorkOrderStatus"], string> = {
  OPEN: "Mới",
  IN_PROGRESS: "Đang xử lý",
  DONE: "Hoàn tất",
  CANCELLED: "Đã hủy",
};
export const STATUS_TONE: Record<Schemas["WorkOrderStatus"], Tone> = {
  OPEN: "active",
  IN_PROGRESS: "warn",
  DONE: "ok",
  CANCELLED: "neutral",
};
// Allowed next statuses (openapi WorkOrderStatus).
export const NEXT_STATUS: Record<Schemas["WorkOrderStatus"], Schemas["WorkOrderStatus"][]> = {
  OPEN: ["IN_PROGRESS", "CANCELLED"],
  IN_PROGRESS: ["DONE", "CANCELLED"],
  DONE: [],
  CANCELLED: [],
};

export const SOURCE_LABEL: Record<Schemas["Citation"]["source_type"], string> = {
  manual: "Sách hướng dẫn",
  official_support_article: "Trang hỗ trợ chính hãng",
  ifixit_guide: "iFixit",
  web_article: "Bài viết web",
};
export const TRUST_LABEL: Record<Schemas["Citation"]["trust_level"], string> = {
  high: "Độ tin cậy cao",
  medium: "Độ tin cậy trung bình",
  low: "Độ tin cậy thấp",
};

export const DEGRADED_LABEL: Record<Schemas["AssistantReply"]["degraded"][number], string> = {
  llm_unavailable: "Trợ lý AI đang tạm ngừng: nội dung lấy trực tiếp từ tài liệu.",
  dense_unavailable: "Tìm kiếm theo ngữ nghĩa đang tạm ngừng: kết quả có thể kém chính xác hơn.",
  rerank_skipped: "Kết quả tra cứu lần này chưa được sắp xếp kỹ như thường lệ.",
  ocr_unavailable: "Chức năng đọc ảnh đang tạm ngừng: hãy nhập mã lỗi bằng tay.",
};

export const SLOT_LABEL = {
  category_id: "Loại thiết bị",
  brand_id: "Hãng",
  model_id: "Model",
  error_code_id: "Mã lỗi",
  symptom_ids: "Triệu chứng",
} as const;

/** The names of data/vocab/categories.jsonl: a report finds its device by the same text (categoryOf). */
export const CATEGORY_LABEL: Record<string, string> = {
  washer: "Máy giặt",
  air_conditioner: "Máy lạnh",
  refrigerator: "Tủ lạnh",
  television: "Tivi",
  ro_purifier: "Máy lọc nước RO",
  robot_vacuum: "Robot hút bụi",
  cooktop: "Bếp từ / bếp hồng ngoại",
  rice_cooker: "Nồi cơm điện",
  air_fryer: "Nồi chiên không dầu",
  fan: "Quạt điện",
  water_heater: "Máy nước nóng",
  dryer: "Máy sấy quần áo",
  dishwasher: "Máy rửa chén",
  freezer: "Tủ đông, tủ mát",
  oven: "Lò nướng",
  range_hood: "Máy hút mùi",
  pressure_cooker: "Nồi áp suất điện",
  kettle: "Ấm siêu tốc",
  blender: "Máy xay sinh tố",
  air_cooler: "Quạt điều hòa",
  air_purifier: "Máy lọc không khí",
  dehumidifier: "Máy hút ẩm",
  room_heater: "Máy sưởi",
  iron: "Bàn ủi",
  water_dispenser: "Cây nước nóng lạnh",
  vacuum_cleaner: "Máy hút bụi",
  lighting: "Bóng đèn, công tắc, ổ cắm, aptomat",
  microwave: "Lò vi sóng",
  gas_appliance: "Thiết bị dùng gas",
};

// The API sends ids: "samsung:washer:5C" → "5C", "lg" → "LG".
// ponytail: names are read from the ids, but for the few that differ; use the catalogue when the list grows.
const BRAND_LABEL: Record<string, string> = { ao_smith: "A. O. Smith", hoa_phat: "Hòa Phát", locknlock: "LocknLock", fujie: "FujiE" };
const tail = (id: string) => id.split(":").at(-1)!;
export const codeName = tail;
export const modelName = (id: string) => tail(id).toUpperCase();
export const brandName = (id: string) => BRAND_LABEL[id] ?? (id.length <= 3 ? id.toUpperCase() : id[0].toUpperCase() + id.slice(1));
export const categoryName = (id: string) => CATEGORY_LABEL[id] ?? id.replaceAll("_", " ");
export const deviceName = (s: Pick<Slots, "category_id" | "brand_id">) =>
  [s.category_id && categoryName(s.category_id), s.brand_id && brandName(s.brand_id)].filter(Boolean).join(" ");

/** Confirmed slots in words. */
export function slotText(slots: SlotsPatch): string {
  const { category_id, brand_id, model_id, error_code_id, symptom_ids } = slots;
  return [
    category_id && categoryName(category_id),
    brand_id && brandName(brand_id),
    model_id && `model ${modelName(model_id)}`,
    error_code_id && `mã lỗi ${codeName(error_code_id)}`,
    symptom_ids?.length && `${symptom_ids.length} triệu chứng đã chọn`,
  ]
    .filter(Boolean)
    .join(", ");
}

/** "Hôm nay", "Hôm qua" or the date: the heading that groups a list by day. */
export function dayLabel(iso: string): string {
  const day = (d: Date) => new Date(d).setHours(0, 0, 0, 0);
  const days = Math.round((day(new Date()) - day(new Date(iso))) / 86_400_000);
  if (days <= 0) return "Hôm nay";
  return days === 1 ? "Hôm qua" : new Date(iso).toLocaleDateString("vi-VN", { day: "numeric", month: "long", year: "numeric" });
}
export const fmtClock = (iso: string) => new Date(iso).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
export const fmtDay = (iso: string) => new Date(iso).toLocaleDateString("vi-VN", { day: "numeric", month: "numeric" });
export function fmtTime(iso: string): string {
  return new Date(iso).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}

/** A title made of the user's own first words starts with a capital, like the others. */
export const shownTitle = (title: string) => title.charAt(0).toLocaleUpperCase("vi") + title.slice(1);
