// Vietnamese labels for API enums (NFR-03). Keys are the openapi enum values.
import type { Schemas, SlotsPatch } from "./api";

type FsmState = Schemas["FsmState"];

export const STATE_LABEL: Record<FsmState, string> = {
  IDENTIFY: "Nhận diện thiết bị",
  SAFETY_CHECK: "Kiểm tra an toàn",
  RETRIEVE: "Tra cứu tài liệu",
  DIAGNOSE: "Chẩn đoán",
  GUIDE: "Hướng dẫn",
  VERIFY: "Kiểm tra kết quả",
  RESOLVED: "Đã khắc phục",
  ESCALATED: "Chuyển kỹ thuật viên",
  BLOCKED: "Dừng vì an toàn",
};
export const PROGRESS: FsmState[] = ["IDENTIFY", "SAFETY_CHECK", "RETRIEVE", "DIAGNOSE", "GUIDE", "VERIFY"];
export const TERMINAL: FsmState[] = ["RESOLVED", "ESCALATED", "BLOCKED"];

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
  high: "tin cậy cao",
  medium: "tin cậy trung bình",
  low: "tin cậy thấp",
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

export const CATEGORY_LABEL: Record<string, string> = {
  washer: "Máy giặt",
  air_conditioner: "Máy lạnh",
  refrigerator: "Tủ lạnh",
  television: "Tivi",
};

/** Confirmed slots in words. The API sends ids: "samsung:washer:5C" → "5C", "lg" → "LG".
 *  ponytail: names are read from the ids; use the catalogue when an id stops resembling its name. */
export function slotText(slots: SlotsPatch): string {
  const name = (id: string) => id.split(":").at(-1)!;
  const { category_id, brand_id, model_id, error_code_id, symptom_ids } = slots;
  const brand = brand_id && (brand_id.length <= 2 ? brand_id.toUpperCase() : brand_id[0].toUpperCase() + brand_id.slice(1));
  return [
    category_id && (CATEGORY_LABEL[category_id] ?? category_id.replaceAll("_", " ")),
    brand,
    model_id && `model ${name(model_id).toUpperCase()}`,
    error_code_id && `mã lỗi ${name(error_code_id)}`,
    symptom_ids?.length && `${symptom_ids.length} triệu chứng đã chọn`,
  ]
    .filter(Boolean)
    .join(", ");
}

export function fmtTime(iso: string): string {
  return new Date(iso).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}
