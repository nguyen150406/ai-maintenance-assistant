"use client";

import { ChevronLeft, SearchX } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Report, ReportActions, deviceOf } from "@/components/Report";
import { PageSkeleton } from "@/components/Shell";
import { Badge, Button, EmptyState, Field, Notice, btn, toast } from "@/components/ui";
import { api, ok, type Schemas, type WorkOrder } from "@/lib/api";
import { NEXT_STATUS, STATUS_LABEL, STATUS_TONE, fmtTime } from "@/lib/labels";

const ACTION: Partial<Record<Schemas["WorkOrderStatus"], string>> = {
  IN_PROGRESS: "Bắt đầu xử lý",
  DONE: "Đánh dấu hoàn tất",
  CANCELLED: "Hủy phiếu",
};

/** One work order: hand-off sheet, status changes and note (FR-11). */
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

  async function update(body: Schemas["WorkOrderUpdate"], done: string) {
    setError(null);
    try {
      setWo(await ok(api.PATCH("/work-orders/{work_order_id}", { params: { path: { work_order_id: id } }, body })));
      toast(done);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  if (!wo) {
    if (!error) return <PageSkeleton />;
    return (
      <EmptyState icon={SearchX} title="Không mở được phiếu này" action={<Link href="/work-orders" className={btn()}>Về danh sách phiếu</Link>}>
        {error}
      </EmptyState>
    );
  }
  return (
    <section className="page wide">
      <Link href="/work-orders" className="back">
        <ChevronLeft size={17} aria-hidden /> Tất cả phiếu
      </Link>
      <header className="page-head">
        <h1>{deviceOf(wo.summary)}</h1>
        <Badge tone={STATUS_TONE[wo.status]}>{STATUS_LABEL[wo.status]}</Badge>
      </header>
      <div className="two">
        <Report summary={wo.summary} />
        <aside>
          <section>
            <h2>Tiến độ</h2>
            <dl className="facts">
              <dt>Tạo lúc</dt>
              <dd>{fmtTime(wo.created_at)}</dd>
              <dt>Cập nhật</dt>
              <dd>{fmtTime(wo.updated_at)}</dd>
            </dl>
            {NEXT_STATUS[wo.status].map((s) => (
              <Button key={s} variant={s === "CANCELLED" ? "danger" : "primary"} onClick={() => update({ status: s }, `Phiếu đã chuyển sang “${STATUS_LABEL[s]}”`)}>
                {ACTION[s]}
              </Button>
            ))}
            {error && <Notice tone="danger" role="alert">{error}</Notice>}
          </section>
          <section>
            <Field label="Ghi chú">
              <textarea className="input" value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000} />
            </Field>
            <Button disabled={note === (wo.note ?? "")} onClick={() => update({ note }, "Đã lưu ghi chú")}>
              Lưu ghi chú
            </Button>
          </section>
          <section>
            <h2>Gửi phiếu</h2>
            <ReportActions summary={wo.summary} />
            <Link href={`/sessions/${wo.session_id}`}>Xem phiên chẩn đoán</Link>
          </section>
        </aside>
      </div>
    </section>
  );
}
