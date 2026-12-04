"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Support } from "@/components/Reply";
import { api, ApiError, ok, type EscalationSummary } from "@/lib/api";
import { REASON_LABEL } from "@/lib/labels";

const OUTCOME = { resolved: "đã khắc phục", not_resolved: "chưa được", skipped: "bỏ qua", unknown: "chưa rõ" };

/** Summary for a technician (FR-11): copy, download, or save as a work order. */
export default function SummaryPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [summary, setSummary] = useState<EscalationSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    ok(api.GET("/sessions/{session_id}/escalation-summary", { params: { path: { session_id: id } } })).then(
      setSummary,
      (e) => setError(e.message),
    );
  }, [id]);

  async function save() {
    setError(null);
    try {
      const wo = await ok(api.POST("/work-orders", { body: { session_id: id, ...(note.trim() && { note: note.trim() }) } }));
      router.push(`/work-orders/${wo.work_order_id}`);
    } catch (e) {
      setError(e instanceof ApiError && e.code === "work_order_exists" ? "Phiên này đã có phiếu công việc." : (e as Error).message);
    }
  }
  async function copy() {
    if (!summary) return;
    await navigator.clipboard.writeText(summary.text);
    setCopied(true);
  }

  if (!summary) return <p className={error ? "error" : "muted"}>{error ?? "Đang tải…"}</p>;
  const device = [summary.device.category, summary.device.brand, summary.device.model_code].filter(Boolean).join(" ");
  const download = `data:text/plain;charset=utf-8,${encodeURIComponent(summary.text)}`;

  return (
    <section className="card">
      <h1>Tóm tắt cho kỹ thuật viên</h1>
      <dl className="facts">
        <dt>Thiết bị</dt>
        <dd>{device || "Chưa rõ"}</dd>
        <dt>Triệu chứng</dt>
        <dd>{summary.symptoms.join(", ") || "Chưa rõ"}</dd>
        <dt>Mã lỗi</dt>
        <dd>{summary.error_codes.join(", ") || "Không có"}</dd>
        <dt>Lý do</dt>
        <dd>{REASON_LABEL[summary.reason]}</dd>
      </dl>
      {summary.steps_tried.length > 0 && (
        <>
          <h2>Các bước đã thử</h2>
          <ol>
            {summary.steps_tried.map((s, i) => (
              <li key={i}>
                {s.text} <span className="muted">({OUTCOME[s.outcome]})</span>
              </li>
            ))}
          </ol>
        </>
      )}
      <Support support={summary.support} />
      <div className="row">
        <button type="button" className="secondary" onClick={copy}>
          {copied ? "Đã chép" : "Chép nội dung"}
        </button>
        <a className="button secondary" href={download} download={`tom-tat-${id.slice(0, 8)}.txt`}>
          Tải xuống
        </a>
      </div>
      <h2>Lưu thành phiếu công việc</h2>
      <label>
        Ghi chú (không bắt buộc)
        <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} maxLength={1000} />
      </label>
      {error && <p className="error">{error}</p>}
      <div className="row">
        <button type="button" onClick={save}>
          Lưu phiếu
        </button>
        <Link href={`/sessions/${id}`}>Quay lại phiên chẩn đoán</Link>
      </div>
    </section>
  );
}
