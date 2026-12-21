"use client";

import { ChevronLeft, SearchX } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Report, ReportActions } from "@/components/Report";
import { PageSkeleton } from "@/components/Shell";
import { Button, EmptyState, Field, Notice, btn, toast } from "@/components/ui";
import { api, ApiError, ok, type EscalationSummary } from "@/lib/api";

/** Hand-off to a technician (FR-11): the sheet, ways to send it, or save it as a work order. */
export default function SummaryPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [summary, setSummary] = useState<EscalationSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [exists, setExists] = useState(false);

  useEffect(() => {
    ok(api.GET("/sessions/{session_id}/escalation-summary", { params: { path: { session_id: id } } })).then(
      setSummary,
      (e) => setError(e.message),
    );
  }, [id]);

  async function save() {
    setError(null);
    setSaving(true);
    try {
      const wo = await ok(api.POST("/work-orders", { body: { session_id: id, ...(note.trim() && { note: note.trim() }) } }));
      toast("Đã lưu phiếu công việc");
      router.push(`/work-orders/${wo.work_order_id}`);
    } catch (e) {
      if (e instanceof ApiError && e.code === "work_order_exists") setExists(true);
      else setError((e as Error).message);
      setSaving(false);
    }
  }

  if (!summary) {
    if (!error) return <PageSkeleton />;
    return (
      <EmptyState icon={SearchX} title="Chưa có phiếu bàn giao" action={<Link href={`/sessions/${id}`} className={btn()}>Về phiên chẩn đoán</Link>}>
        {error}
      </EmptyState>
    );
  }
  return (
    <section className="page wide">
      <Link href={`/sessions/${id}`} className="back">
        <ChevronLeft size={17} aria-hidden /> Quay lại phiên chẩn đoán
      </Link>
      <header className="page-head">
        <h1>Bàn giao cho kỹ thuật viên</h1>
      </header>
      <div className="two">
        <Report summary={summary} />
        <aside>
          <section>
            <h2>Gửi phiếu</h2>
            <ReportActions summary={summary} />
          </section>
          <section>
            <h2>Theo dõi việc sửa chữa</h2>
            <p className="muted">Lưu thành phiếu công việc để ghi lại tiến độ.</p>
            {exists ? (
              <Notice>
                Phiên này đã có phiếu công việc. <Link href="/work-orders">Mở danh sách phiếu</Link>
              </Notice>
            ) : (
              <>
                <Field label="Ghi chú (không bắt buộc)">
                  <textarea className="input" value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000} placeholder="Địa chỉ, giờ hẹn, số điện thoại" />
                </Field>
                {error && <Notice tone="danger" role="alert">{error}</Notice>}
                <Button variant="primary" disabled={saving} onClick={save}>
                  Lưu phiếu
                </Button>
              </>
            )}
          </section>
        </aside>
      </div>
    </section>
  );
}
