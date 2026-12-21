"use client";


import { SearchX } from "lucide-react";
import Link from "next/link";
import { EmptyState, btn } from "@/components/ui";

export default function NotFound() {
  return (
    <EmptyState icon={SearchX} title="Không có trang này" action={<Link href="/" className={btn("primary")}>Về trang chẩn đoán</Link>}>
      Đường dẫn có thể đã cũ hoặc bị gõ nhầm.
    </EmptyState>
  );
}
