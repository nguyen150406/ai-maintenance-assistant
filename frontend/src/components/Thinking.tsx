"use client";

import { useEffect, useState } from "react";
import { Drum } from "@/components/icons";

// The order the server works in; the times are its usual ones (search about 4 s, writing about 3 s).
const STAGES: [number, string][] = [
  [0, "Đang kiểm tra an toàn"],
  [900, "Đang tra cứu tài liệu sửa chữa"],
  [4800, "Đang soạn hướng dẫn"],
  [14000, "Sắp xong, câu này cần thêm chút thời gian"],
];

export function Thinking() {
  const [label, setLabel] = useState(STAGES[0][1]);
  useEffect(() => {
    const timers = STAGES.slice(1).map(([ms, text]) => setTimeout(() => setLabel(text), ms));
    return () => timers.forEach(clearTimeout);
  }, []);
  return (
    <div className="assistant thinking" role="status">
      <Drum spinning />
      <p>{label}…</p>
    </div>
  );
}
