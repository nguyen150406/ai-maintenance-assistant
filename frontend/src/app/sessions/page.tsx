"use client";

import { SearchX, Trash2 } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Appliance } from "@/components/Appliance";
import { DeviceIcon } from "@/components/icons";
import { PageSkeleton, useUser } from "@/components/Shell";
import { Badge, Button, Confirm, EmptyState, IconButton, LoadError, Notice, PageTitle, SearchField, Tabs, btn, focusTitle, toast } from "@/components/ui";
import { allPages, api, ok, type SessionSummary } from "@/lib/api";
import { shownTitle, STATE_LABEL, TERMINAL, dayLabel, fmtClock, stateTone } from "@/lib/labels";
import { matches } from "@/lib/search";

const FILTERS = {
  all: { label: "Tất cả", test: (_: SessionSummary) => true },
  open: { label: "Đang sửa dở", test: (s: SessionSummary) => !TERMINAL.includes(s.state) },
  resolved: { label: "Đã khắc phục", test: (s: SessionSummary) => s.state === "RESOLVED" },
  technician: { label: "Cần kỹ thuật viên", test: (s: SessionSummary) => s.state === "ESCALATED" },
  stopped: { label: STATE_LABEL.BLOCKED, test: (s: SessionSummary) => s.state === "BLOCKED" },
};
type Filter = keyof typeof FILTERS;

/** Diagnosis history by day, newest first; search, filter, delete one or all (FR-12). */
export default function HistoryPage() {
  const { refreshRecent } = useUser();
  const [items, setItems] = useState<SessionSummary[] | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Filter>("all");

  const load = useCallback(async () => {
    setError(null);
    try {
      setItems(await allPages((query) => ok(api.GET("/sessions", { params: { query } }))));
    } catch (e) {
      setError(e as Error);
    }
  }, []);
  useEffect(() => void load(), [load]);

  async function changed(message: string) {
    toast(message);
    await load();
    refreshRecent();
    focusTitle();
  }

  if (!items) return error ? <LoadError error={error} title="Không tải được lịch sử" onRetry={load} /> : <PageSkeleton />;
  if (items.length === 0) {
    return (
      <section className="page">
        <PageTitle>Lịch sử chẩn đoán</PageTitle>
        <header className="page-head">
          <h1>Lịch sử chẩn đoán</h1>
        </header>
        <EmptyState inline art={<Appliance category="washer" />} title="Chưa có phiên nào" action={<Link href="/" className={btn("primary")}>Bắt đầu chẩn đoán</Link>}>
          Mỗi lần bạn hỏi về một sự cố, các bước và kết quả được lưu ở đây để xem lại.
        </EmptyState>
      </section>
    );
  }
  const found = items.filter((s) => matches(s.title, query));
  const shown = found.filter(FILTERS[filter].test);
  const days = [...new Set(shown.map((s) => dayLabel(s.updated_at)))];
  return (
    <section className="page">
      <PageTitle>Lịch sử chẩn đoán</PageTitle>
      <header className="page-head">
        <h1>Lịch sử chẩn đoán</h1>
        <Confirm
          trigger={(ask) => (
            <Button variant="ghost" onClick={ask}>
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
        <Tabs
          label="Lọc theo kết quả"
          items={(Object.keys(FILTERS) as Filter[]).filter((id) => id !== "stopped" || id === filter || items.some(FILTERS.stopped.test)).map((id) => ({ id, label: FILTERS[id].label, count: found.filter(FILTERS[id].test).length }))}
          value={filter}
          onChange={setFilter}
        />
        <SearchField aria-label="Tìm phiên chẩn đoán" placeholder="Tìm thiết bị, mã lỗi" value={query} onChange={(e) => setQuery(e.target.value)} />
      </div>
      {error && <Notice tone="danger" role="alert">{error.message}</Notice>}
      {shown.length === 0 && (
        <EmptyState
          inline
          icon={SearchX}
          title={found.length > 0 ? `Không có phiên nào trong mục “${FILTERS[filter].label}”` : "Không có phiên nào phù hợp"}
          action={
            found.length > 0 ? (
              <Button onClick={() => setFilter("all")}>Xem {found.length} phiên ở các mục khác</Button>
            ) : (
              <Button onClick={() => setQuery("")}>Xóa từ khóa</Button>
            )
          }
        >
          {found.length === 0 && "Thử từ khóa ngắn hơn, ví dụ tên máy hoặc mã lỗi."}
        </EmptyState>
      )}
      {days.map((day) => (
        <section key={day} className="day">
          <h2>{day}</h2>
          <ul className="list">
            {shown.filter((s) => dayLabel(s.updated_at) === day).map((s) => (
              <li key={s.session_id}>
                <DeviceIcon category={s.slots.category_id} />
                <Link href={`/sessions/${s.session_id}`}>{shownTitle(s.title).replace("mã lỗi ", "mã\u00a0lỗi\u00a0")}</Link>
                <Badge tone={stateTone(s.state)}>{TERMINAL.includes(s.state) ? STATE_LABEL[s.state] : "Đang sửa dở"}</Badge>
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
