"use client";

import { History, SearchX, Trash2 } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { DeviceTile } from "@/components/Appliance";
import { PageSkeleton, useUser } from "@/components/Shell";
import { Badge, Button, Confirm, EmptyState, IconButton, Notice, SearchField, Tabs, btn, toast } from "@/components/ui";
import { api, ok, type SessionSummary } from "@/lib/api";
import { STATE_LABEL, TERMINAL, dayLabel, fmtClock, stateTone } from "@/lib/labels";
import { matches } from "@/lib/search";

const FILTERS = {
  all: { label: "Tất cả", test: (_: SessionSummary) => true },
  open: { label: "Đang làm dở", test: (s: SessionSummary) => !TERMINAL.includes(s.state) },
  resolved: { label: "Đã khắc phục", test: (s: SessionSummary) => s.state === "RESOLVED" },
  technician: { label: "Cần kỹ thuật viên", test: (s: SessionSummary) => s.state === "ESCALATED" || s.state === "BLOCKED" },
};
type Filter = keyof typeof FILTERS;

/** Diagnosis history by day, newest first; search, filter, delete one or all (FR-12). */
export default function HistoryPage() {
  const { refreshRecent } = useUser();
  const [items, setItems] = useState<SessionSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Filter>("all");

  const load = useCallback(async () => {
    // ponytail: loads every page (50 each) and searches here; add a search parameter to the API when
    // histories reach several hundred sessions.
    try {
      const all: SessionSummary[] = [];
      for (let page = 1; ; page++) {
        const p = await ok(api.GET("/sessions", { params: { query: { page, page_size: 50 } } }));
        all.push(...p.items);
        if (p.items.length === 0 || all.length >= p.total) break;
      }
      setItems(all);
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);
  useEffect(() => void load(), [load]);

  async function changed(message: string) {
    toast(message);
    await load();
    refreshRecent();
  }

  if (!items) return error ? <EmptyState icon={SearchX} title="Không tải được lịch sử" action={<Button onClick={load}>Thử lại</Button>}>{error}</EmptyState> : <PageSkeleton />;
  if (items.length === 0) {
    return (
      <EmptyState icon={History} title="Chưa có phiên chẩn đoán nào" action={<Link href="/" className={btn("primary")}>Bắt đầu chẩn đoán</Link>}>
        Mỗi lần bạn hỏi về một sự cố, các bước và kết quả được lưu ở đây để xem lại.
      </EmptyState>
    );
  }
  const found = items.filter((s) => matches(s.title, query));
  const shown = found.filter(FILTERS[filter].test);
  const days = [...new Set(shown.map((s) => dayLabel(s.updated_at)))];
  return (
    <section className="page">
      <header className="page-head">
        <h1>Lịch sử chẩn đoán</h1>
        <Confirm
          trigger={(ask) => (
            <Button variant="danger" onClick={ask}>
              Xóa toàn bộ
            </Button>
          )}
          title="Xóa toàn bộ lịch sử?"
          body={`${items.length} phiên chẩn đoán cùng ảnh đã tải lên sẽ bị xóa. Không thể hoàn tác.`}
          action="Xóa toàn bộ"
          onConfirm={async () => {
            await ok(api.DELETE("/sessions"));
            await changed("Đã xóa toàn bộ lịch sử");
          }}
        />
      </header>
      <div className="filters">
        <SearchField aria-label="Tìm phiên chẩn đoán" placeholder="Tìm thiết bị, mã lỗi" value={query} onChange={(e) => setQuery(e.target.value)} />
        <Tabs
          label="Lọc theo kết quả"
          items={(Object.keys(FILTERS) as Filter[]).map((id) => ({ id, label: FILTERS[id].label, count: found.filter(FILTERS[id].test).length }))}
          value={filter}
          onChange={setFilter}
        />
      </div>
      {error && <Notice tone="danger" role="alert">{error}</Notice>}
      {shown.length === 0 && (
        <EmptyState inline icon={SearchX} title="Không có phiên nào phù hợp" action={<Button onClick={() => (setQuery(""), setFilter("all"))}>Xóa bộ lọc</Button>}>
          Thử từ khóa ngắn hơn, hoặc chọn “Tất cả”.
        </EmptyState>
      )}
      {days.map((day) => (
        <section key={day} className="day">
          <h2>{day}</h2>
          <ul className="list">
            {shown.filter((s) => dayLabel(s.updated_at) === day).map((s) => (
              <li key={s.session_id}>
                <DeviceTile category={s.slots.category_id} />
                <Link href={`/sessions/${s.session_id}`}>{s.title.replace("mã lỗi ", "mã\u00a0lỗi\u00a0")}</Link>
                <Badge tone={stateTone(s.state)}>{TERMINAL.includes(s.state) ? STATE_LABEL[s.state] : "Đang làm dở"}</Badge>
                <time dateTime={s.updated_at}>{fmtClock(s.updated_at)}</time>
                <Confirm
                  trigger={(ask) => <IconButton label={`Xóa ${s.title}`} data-tip="Xóa" icon={Trash2} side="left" onClick={ask} />}
                  title="Xóa phiên này?"
                  body={`“${s.title}” cùng ảnh đã tải lên sẽ bị xóa. Không thể hoàn tác.`}
                  action="Xóa phiên"
                  onConfirm={async () => {
                    await ok(api.DELETE("/sessions/{session_id}", { params: { path: { session_id: s.session_id } } }));
                    await changed("Đã xóa phiên chẩn đoán");
                  }}
                />
              </li>
            ))}
          </ul>
        </section>
      ))}
    </section>
  );
}
