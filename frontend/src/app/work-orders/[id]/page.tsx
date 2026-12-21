"use client";

import { ChevronLeft } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { PageSkeleton } from "@/components/Shell";
import { api, ok, type Schemas, type WorkOrder } from "@/lib/api";
import { NEXT_STATUS, REASON_LABEL, STATUS_LABEL, fmtTime } from "@/lib/labels";

/** One work order: summary snapshot, status changes and note (FR-11). */
export default function WorkOrderPage() {
  const { id } = useParams<{ id: string }>();
  const [wo, setWo] = useState<WorkOrder | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    ok(api.GET("/work-orders/{work_order_id}", { params: { path: { work_order_id: id } } })).then((w) => {
      setWo(w);
      setNote(w.note ?? "");
    }, (e) => setError(e.message));
  }, [id]);

  async function update(body: Schemas["WorkOrderUpdate"]) {
    setError(null);
    try {
      setWo(await ok(api.PATCH("/work-orders/{work_order_id}", { params: { path: { work_order_id: id } }, body })));
    } catch (e) {
      setError((e as Error).message);
    }
  }

  if (!wo) return error ? <p className="page error">{error}</p> : <PageSkeleton />;
  return (
    <section className="page">
      <Link href="/work-orders" className="back">
        <ChevronLeft size={18} aria-hidden /> Tất cả phiếu
      </Link>
      <h1>
        Phiếu công việc <span className={`badge status-${wo.status.toLowerCase()}`}>{STATUS_LABEL[wo.status]}</span>
      </h1>
      <p className="muted">
        Tạo lúc {fmtTime(wo.created_at)} · cập nhật {fmtTime(wo.updated_at)} ·{" "}
        <Link href={`/sessions/${wo.session_id}`}>Xem phiên chẩn đoán</Link>
      </p>
      <p>
        <strong>Lý do:</strong> {REASON_LABEL[wo.summary.reason]}
      </p>
      <pre className="summary">{wo.summary.text}</pre>
      {NEXT_STATUS[wo.status].length > 0 && (
        <div className="row">
          {NEXT_STATUS[wo.status].map((s) => (
            <button key={s} type="button" className={s === "CANCELLED" ? "secondary" : ""} onClick={() => update({ status: s })}>
              Chuyển sang “{STATUS_LABEL[s]}”
            </button>
          ))}
        </div>
      )}
      <label>
        Ghi chú
        <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000} />
      </label>
      <button type="button" className="secondary" disabled={note === (wo.note ?? "")} onClick={() => update({ note })}>
        Lưu ghi chú
      </button>
      {error && <p className="error">{error}</p>}
    </section>
  );
}
