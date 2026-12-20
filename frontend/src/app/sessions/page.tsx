"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, ok, type Schemas } from "@/lib/api";
import { STATE_LABEL, fmtTime } from "@/lib/labels";

const PAGE_SIZE = 20;

/** Diagnosis history, newest first; delete one or all (FR-12). */
export default function HistoryPage() {
  const [page, setPage] = useState(1);
  const [data, setData] = useState<Schemas["SessionPage"] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    ok(api.GET("/sessions", { params: { query: { page, page_size: PAGE_SIZE } } })).then(setData, (e) =>
      setError(e.message),
    );
  }, [page]);
  useEffect(load, [load]);

  async function remove(session_id: string) {
    if (!confirm("Xóa phiên chẩn đoán này cùng ảnh đã tải lên?")) return;
    await ok(api.DELETE("/sessions/{session_id}", { params: { path: { session_id } } }));
    load();
  }
  async function removeAll() {
    if (!confirm("Xóa toàn bộ lịch sử chẩn đoán? Không thể hoàn tác.")) return;
    await ok(api.DELETE("/sessions"));
    setPage(1);
    load();
  }

  if (!data) return <p className={error ? "error" : "muted"}>{error ?? "Đang tải…"}</p>;
  const pages = Math.max(1, Math.ceil(data.total / PAGE_SIZE));
  return (
    <section>
      <div className="row spread">
        <h1>Lịch sử chẩn đoán</h1>
        {data.total > 0 && (
          <button type="button" className="danger" onClick={removeAll}>
            Xóa toàn bộ
          </button>
        )}
      </div>
      {data.items.length === 0 ? (
        <p className="muted">
          Chưa có phiên nào. <Link href="/">Bắt đầu chẩn đoán</Link>
        </p>
      ) : (
        <ul className="list">
          {data.items.map((s) => (
            <li key={s.session_id}>
              <Link href={`/sessions/${s.session_id}`}>{s.title}</Link>
              <span className={`badge state-${s.state.toLowerCase()}`}>{STATE_LABEL[s.state]}</span>
              <span className="muted">{fmtTime(s.updated_at)}</span>
              <button type="button" className="link danger" onClick={() => remove(s.session_id)}>
                Xóa
              </button>
            </li>
          ))}
        </ul>
      )}
      {pages > 1 && (
        <div className="row">
          <button type="button" className="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            ‹ Trước
          </button>
          <span>
            Trang {page}/{pages}
          </span>
          <button type="button" className="secondary" disabled={page >= pages} onClick={() => setPage(page + 1)}>
            Sau ›
          </button>
        </div>
      )}
    </section>
  );
}
