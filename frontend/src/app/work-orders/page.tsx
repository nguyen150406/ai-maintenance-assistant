"use client";

import { ClipboardList, SearchX } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { DeviceIcon } from "@/components/icons";
import { categoryOf, deviceOf } from "@/components/Report";
import { PageSkeleton } from "@/components/Shell";
import { Badge, Button, EmptyState, btn } from "@/components/ui";
import { api, ok, type Schemas } from "@/lib/api";
import { STATUS_LABEL, STATUS_TONE, dayLabel, fmtClock } from "@/lib/labels";

/** Saved work orders (FR-11, Could). */
export default function WorkOrdersPage() {
  const [data, setData] = useState<Schemas["WorkOrderPage"] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    ok(api.GET("/work-orders", { params: { query: { page_size: 50 } } })).then(setData, (e) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  if (!data) return error ? <EmptyState icon={SearchX} title="Không tải được danh sách phiếu" action={<Button onClick={load}>Thử lại</Button>}>{error}</EmptyState> : <PageSkeleton />;
  if (data.items.length === 0) {
    return (
      <EmptyState icon={ClipboardList} title="Chưa có phiếu công việc" action={<Link href="/sessions" className={btn()}>Xem lịch sử chẩn đoán</Link>}>
        Khi một sự cố cần kỹ thuật viên, bạn có thể lưu phiếu bàn giao và theo dõi việc sửa chữa ở đây.
      </EmptyState>
    );
  }
  return (
    <section className="page">
      <header className="page-head">
        <h1>Phiếu công việc</h1>
      </header>
      <ul className="list orders">
        {data.items.map((w) => (
          <li key={w.work_order_id}>
            <DeviceIcon category={categoryOf(w.summary)} size={21} strokeWidth={1.6} />
            <div>
              <Link href={`/work-orders/${w.work_order_id}`}>{[deviceOf(w.summary), ...w.summary.error_codes.map((c) => `mã lỗi ${c}`)].join(" · ")}</Link>
              <small>{w.note || w.summary.symptoms.join(", ") || "Không có ghi chú"}</small>
            </div>
            <Badge tone={STATUS_TONE[w.status]}>{STATUS_LABEL[w.status]}</Badge>
            <time dateTime={w.created_at}>
              {fmtClock(w.created_at)}, {dayLabel(w.created_at).toLowerCase()}
            </time>
          </li>
        ))}
      </ul>
    </section>
  );
}
