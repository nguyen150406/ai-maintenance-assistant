"use client";

import { Appliance } from "@/components/Appliance";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { DeviceIcon } from "@/components/icons";
import { categoryOf, deviceOf } from "@/components/Report";
import { PageSkeleton } from "@/components/Shell";
import { Badge, EmptyState, LoadError, PageTitle, btn } from "@/components/ui";
import { allPages, api, ok, type WorkOrder } from "@/lib/api";
import { STATUS_LABEL, STATUS_TONE, dayLabel, fmtClock } from "@/lib/labels";

/** Saved work orders (FR-11, Could). */
export default function WorkOrdersPage() {
  const [items, setItems] = useState<WorkOrder[] | null>(null);
  const [error, setError] = useState<Error | null>(null);

  const load = useCallback(() => {
    setError(null);
    allPages((query) => ok(api.GET("/work-orders", { params: { query } }))).then(setItems, setError);
  }, []);
  useEffect(load, [load]);

  if (!items) return error ? <LoadError error={error} title="Không tải được danh sách phiếu" onRetry={load} /> : <PageSkeleton />;
  if (items.length === 0) {
    return (
      <section className="page">
        <PageTitle>Phiếu công việc</PageTitle>
        <header className="page-head">
          <h1>Phiếu công việc</h1>
        </header>
        <EmptyState inline art={<Appliance category="refrigerator" />} title="Chưa có phiếu nào" action={<Link href="/sessions" className={btn()}>Xem lịch sử chẩn đoán</Link>}>
          Khi một sự cố cần kỹ thuật viên, bạn có thể lưu phiếu bàn giao và theo dõi việc sửa chữa ở đây.
        </EmptyState>
      </section>
    );
  }
  return (
    <section className="page">
      <PageTitle>Phiếu công việc</PageTitle>
      <header className="page-head">
        <h1>Phiếu công việc</h1>
      </header>
      <ul className="list orders">
        {items.map((w) => (
          <li key={w.work_order_id}>
            <DeviceIcon category={categoryOf(w.summary)} />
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
