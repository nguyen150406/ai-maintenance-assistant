"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { PageSkeleton } from "@/components/Shell";
import { api, ok, type Schemas } from "@/lib/api";
import { STATUS_LABEL, fmtTime } from "@/lib/labels";

/** Saved work orders (FR-11, Could). */
export default function WorkOrdersPage() {
  const [data, setData] = useState<Schemas["WorkOrderPage"] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    ok(api.GET("/work-orders", { params: { query: { page_size: 50 } } })).then(setData, (e) => setError(e.message));
  }, []);

  if (!data) return error ? <p className="page error">{error}</p> : <PageSkeleton />;
  return (
    <section className="page">
      <h1>Phiếu công việc</h1>
      {data.items.length === 0 ? (
        <p className="empty">Chưa có phiếu nào. Phiếu được tạo từ một phiên đã chuyển cho kỹ thuật viên.</p>
      ) : (
        <ul className="list">
          {data.items.map((w) => (
            <li key={w.work_order_id}>
              <Link href={`/work-orders/${w.work_order_id}`}>
                {[w.summary.device.category, w.summary.device.brand].filter(Boolean).join(" ") || "Thiết bị chưa rõ"}
              </Link>
              <span className={`badge status-${w.status.toLowerCase()}`}>{STATUS_LABEL[w.status]}</span>
              <time className="muted">{fmtTime(w.created_at)}</time>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
