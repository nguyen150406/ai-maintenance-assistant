"use client";

import { ChevronsUpDown, ClipboardList, History, LogOut, Menu, Plus, UserX, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { DeviceIcon, Drum } from "@/components/icons";
import { api, ok, type SessionSummary, type User } from "@/lib/api";

type Context = {
  user: User | null;
  setUser: (u: User | null) => void;
  recent: SessionSummary[];
  refreshRecent: () => void;
};
const UserContext = createContext<Context>({ user: null, setUser: () => {}, recent: [], refreshRecent: () => {} });
export const useUser = () => useContext(UserContext);

const PUBLIC = ["/login"];
const RECENT = 15;

/** Sidebar (new diagnosis, recent sessions, account) + auth guard: every page except /login needs a session
 *  cookie (FR-12). On a narrow screen the sidebar is a drawer. */
export function Shell({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [checked, setChecked] = useState(false);
  const [recent, setRecent] = useState<SessionSummary[]>([]);
  const [open, setOpen] = useState(false);
  const path = usePathname();
  const router = useRouter();
  const isPublic = PUBLIC.includes(path);

  const refreshRecent = useCallback(() => {
    ok(api.GET("/sessions", { params: { query: { page: 1, page_size: RECENT } } })).then(
      (p) => setRecent(p.items),
      () => {},
    );
  }, []);
  useEffect(() => {
    ok(api.GET("/auth/me"))
      .then(setUser, () => setUser(null))
      .finally(() => setChecked(true));
  }, []);
  useEffect(() => {
    if (checked && !user && !isPublic) router.replace(`/login?next=${encodeURIComponent(path)}`);
  }, [checked, user, isPublic, path, router]);
  useEffect(() => {
    setOpen(false);
    if (user) refreshRecent();
  }, [path, user, refreshRecent]);
  useEffect(() => {
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  async function logout() {
    await api.POST("/auth/logout");
    setUser(null);
    router.replace("/login");
  }
  async function deleteAccount() {
    if (!confirm("Xóa tài khoản cùng toàn bộ lịch sử chẩn đoán, ảnh và phiếu công việc? Không thể hoàn tác.")) return;
    await ok(api.DELETE("/auth/me"));
    setUser(null);
    router.replace("/login");
  }

  if (isPublic) {
    return (
      <UserContext.Provider value={{ user, setUser, recent, refreshRecent }}>
        <main className="public">{children}</main>
      </UserContext.Provider>
    );
  }
  const nav = (href: string, label: string, icon: ReactNode) => (
    <Link href={href} aria-current={path === href ? "page" : undefined}>
      {icon}
      {label}
    </Link>
  );
  return (
    <UserContext.Provider value={{ user, setUser, recent, refreshRecent }}>
      <div className={open ? "app drawer-open" : "app"}>
        <header className="topbar">
          <button type="button" className="icon" aria-label="Mở menu" aria-expanded={open} onClick={() => setOpen(true)}>
            <Menu size={22} aria-hidden />
          </button>
          <Link href="/" className="brand">
            <Drum size={24} /> Trợ lý sửa chữa
          </Link>
          <Link href="/" className="icon" aria-label="Chẩn đoán mới">
            <Plus size={22} aria-hidden />
          </Link>
        </header>
        <div className="scrim" onClick={() => setOpen(false)} />
        <aside className="sidebar">
          <div className="sidebar-head">
            <Link href="/" className="brand">
              <Drum /> Trợ lý sửa chữa
            </Link>
            <button type="button" className="icon close" aria-label="Đóng menu" onClick={() => setOpen(false)}>
              <X size={20} aria-hidden />
            </button>
          </div>
          <Link href="/" className="button new">
            <Plus size={18} aria-hidden /> Chẩn đoán mới
          </Link>
          <nav className="recent" aria-label="Phiên gần đây">
            {groups(recent).map(([label, items]) => (
              <section key={label}>
                <h2>{label}</h2>
                {items.map((s) => (
                  <Link
                    key={s.session_id}
                    href={`/sessions/${s.session_id}`}
                    title={s.title}
                    aria-current={path.startsWith(`/sessions/${s.session_id}`) ? "page" : undefined}
                  >
                    <DeviceIcon category={s.slots.category_id} />
                    <span>{s.title}</span>
                  </Link>
                ))}
              </section>
            ))}
            {user && recent.length === 0 && <p className="muted">Các phiên chẩn đoán của bạn sẽ hiện ở đây.</p>}
          </nav>
          <nav className="places" aria-label="Trang khác">
            {nav("/sessions", "Tất cả lịch sử", <History size={18} strokeWidth={1.75} aria-hidden />)}
            {nav("/work-orders", "Phiếu công việc", <ClipboardList size={18} strokeWidth={1.75} aria-hidden />)}
          </nav>
          {user && (
            <details className="account">
              <summary>
                <span className="avatar" aria-hidden>
                  {user.email[0].toUpperCase()}
                </span>
                <span className="email">{user.email}</span>
                <ChevronsUpDown size={16} aria-hidden />
              </summary>
              <div className="account-menu">
                <button type="button" onClick={logout}>
                  <LogOut size={16} aria-hidden /> Đăng xuất
                </button>
                <button type="button" className="danger" onClick={deleteAccount}>
                  <UserX size={16} aria-hidden /> Xóa tài khoản
                </button>
              </div>
            </details>
          )}
        </aside>
        <main>{user ? children : <PageSkeleton />}</main>
      </div>
    </UserContext.Provider>
  );
}

/** Placeholder lines while a page loads. */
export function PageSkeleton() {
  return (
    <div className="page skeleton" role="status" aria-label="Đang tải">
      <i style={{ width: "45%", height: "1.6rem" }} />
      <i style={{ width: "90%" }} />
      <i style={{ width: "75%" }} />
      <i style={{ width: "82%" }} />
    </div>
  );
}

function groups(items: SessionSummary[]): [string, SessionSummary[]][] {
  const today = new Date().setHours(0, 0, 0, 0);
  const label = (s: SessionSummary) => {
    const at = new Date(s.updated_at).getTime();
    return at >= today ? "Hôm nay" : at >= today - 7 * 86_400_000 ? "7 ngày qua" : "Trước đó";
  };
  return ["Hôm nay", "7 ngày qua", "Trước đó"]
    .map((g): [string, SessionSummary[]] => [g, items.filter((s) => label(s) === g)])
    .filter(([, list]) => list.length > 0);
}
