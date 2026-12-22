"use client";

import Link from "next/link";
import { Appliance } from "@/components/Appliance";
import { EmptyState, btn } from "@/components/ui";

export default function NotFound() {
  return (
    <EmptyState art={<Appliance category="television" code="404" />} title="Không có trang này" action={<Link href="/" className={btn("primary")}>Về trang chẩn đoán</Link>}>
      Đường dẫn có thể đã cũ hoặc bị gõ nhầm.
    </EmptyState>
  );
}
