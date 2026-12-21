"use client";

import { ChevronLeft } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Report, ReportActions, deviceOf } from "@/components/Report";
import { PageSkeleton } from "@/components/Shell";
import { Badge, Button, Confirm, Field, LoadError, Notice, PageTitle, btn, focusTitle, toast } from "@/components/ui";
import { api, ok, type Schemas, type WorkOrder } from "@/lib/api";
import { NEXT_STATUS, STATUS_LABEL, STATUS_TONE, fmtTime } from "@/lib/labels";

const ACTION: Partial<Record<Schemas["WorkOrderStatus"], string>> = {
  IN_PROGRESS: "Bắt đầu xử lý",
  DONE: "Đánh dấu hoàn tất",
  CANCELLED: "Hủy phiếu",
};
/** Statuses that cannot be left again: ask first. */
const FINAL: Partial<Record<Schemas["WorkOrderStatus"], { title: string; body: string }>> = {
  DONE: { title: "Máy đã sửa xong?", body: "Phiếu hoàn tất không mở lại được. Bạn vẫn xem và in được nội dung phiếu." },
  CANCELLED: { title: "Hủy phiếu này?", body: "Phiếu đã hủy không mở lại được. Bạn vẫn xem được nội dung phiếu và phiên chẩn đoán." },
};

/** One work order: hand-off sheet, status changes and note (FR-11). */
export default function WorkOrderPage() {
  const { id } = useParams<{ id: string }>();
  const [wo, setWo] = useState<WorkOrder | null>(null);
  const [note, setNote] = useState("");
  const [failed, setFailed] = useState<Error | null>(null);
  const [error, setError] = useState<{ at: "status" | "note"; message: string } | null>(null);
  const [saving, setSaving] = useState<"status" | "note" | null>(null);

  const load = useCallback(() => {
    setFailed(null);
    ok(api.GET("/work-orders/{work_order_id}", { params: { path: { work_order_id: id } } })).then((w) => {
      setWo(w);
      setNote(w.note ?? "");
    }, setFailed);
  }, [id]);
  useEffect(load, [load]);

  const patch = async (body: Schemas["WorkOrderUpdate"], done: string) => {
    setWo(await ok(api.PATCH("/work-orders/{work_order_id}", { params: { path: { work_order_id: id } }, body })));
    toast(done);
  };
  async function update(at: "status" | "note", ...change: Parameters<typeof patch>) {
    setError(null);
    setSaving(at);
    await patch(...change).catch((e) => setError({ at, message: e.message }));
    setSaving(null);
  }

  if (!wo) {
    if (!failed) return <PageSkeleton />;
    return <LoadError error={failed} title="Không mở được phiếu này" back={<Link href="/work-orders" className={btn()}>Về danh sách phiếu</Link>} onRetry={load} />;
  }
  return (
    <section className="page wide">
      <PageTitle>{`Phiếu: ${deviceOf(wo.summary)}`}</PageTitle>
      <Link href="/work-orders" className="back">
        <ChevronLeft aria-hidden /> Tất cả phiếu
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
            {NEXT_STATUS[wo.status].map((s) => {
              const change = [{ status: s }, `Phiếu đã chuyển sang “${STATUS_LABEL[s]}”`] as const;
              const button = (press: () => void) => (
                <Button key={s} variant={s === "CANCELLED" ? "danger" : "primary"} busy={saving === "status"} onClick={press}>
                  {ACTION[s]}
                </Button>
              );
              const ask = FINAL[s];
              if (!ask) return button(() => update("status", ...change));
              return <Confirm key={s} trigger={button} {...ask} action={ACTION[s]!} variant={s === "CANCELLED" ? "stop" : "primary"} onConfirm={() => patch(...change).then(() => void focusTitle())} />;
            })}
            {error?.at === "status" && <Notice tone="danger" role="alert">{error.message}</Notice>}
          </section>
          <section>
            <Field label="Ghi chú">
              <textarea className="input" value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000} />
            </Field>
            <Button disabled={note === (wo.note ?? "")} busy={saving === "note"} onClick={() => update("note", { note }, "Đã lưu ghi chú")}>
              Lưu ghi chú
            </Button>
            {error?.at === "note" && <Notice tone="danger" role="alert">{error.message}</Notice>}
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
