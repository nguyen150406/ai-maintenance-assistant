"use client";

import { CircleAlert } from "lucide-react";
import { Button, EmptyState } from "@/components/ui";

/** A page that crashed. The sidebar stays, and saved diagnoses are not affected. */
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <EmptyState icon={CircleAlert} title="Trang này vừa gặp lỗi" action={<Button variant="primary" onClick={reset}>Mở lại trang</Button>}>
      Các phiên chẩn đoán đã lưu không bị ảnh hưởng. Nếu lỗi lặp lại, hãy mở phiên khác từ lịch sử.
    </EmptyState>
  );
}
