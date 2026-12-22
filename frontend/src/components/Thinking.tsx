"use client";

import { useEffect, useState } from "react";
import { Dial } from "@/components/icons";

// The order the server works in; the times are its usual ones (search about 4 s, writing about 3 s).
const STAGES: [number, string][] = [
  [0, "Đang kiểm tra an toàn"],
  [900, "Đang tra cứu tài liệu sửa chữa"],
  [4800, "Đang soạn hướng dẫn"],
  [14000, "Sắp xong, câu này cần thêm chút thời gian"],
  [35000, "Lâu hơn thường lệ. Bạn cứ chờ, hoặc rời trang: câu trả lời vẫn được lưu trong lịch sử"],
];

/** While the answer is prepared: the dial moves one position for each stage. */
export function Thinking() {
  const [stage, setStage] = useState(0);
  useEffect(() => {
    const timers = STAGES.slice(1).map(([ms], i) => setTimeout(() => setStage(i + 1), ms));
    return () => timers.forEach(clearTimeout);
  }, []);
  return (
    <div className="thinking" role="status">
      <Dial size={22} at={Math.min(stage, 4) as 4} waiting />
      <p key={stage}>{STAGES[stage][1]}…</p>
    </div>
  );
}
