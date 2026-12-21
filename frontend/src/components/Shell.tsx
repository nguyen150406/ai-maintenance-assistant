"use client";

import { ChevronsUpDown, ClipboardList, History, LogOut, Menu, Monitor, Moon, PanelLeft, Plus, Sun, UserX, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { Dial, DeviceIcon } from "@/components/icons";
import { Confirm, IconButton, Skeleton, Tabs, Toaster } from "@/components/ui";
import { api, ok, type SessionSummary, type User } from "@/lib/api";
import { getTheme, isCollapsed, setCollapsed, setTheme, type Theme } from "@/lib/preferences";

type Context = {
  user: User | null;
  setUser: (u: User | null) => void;
  recent: SessionSummary[];
  refreshRecent: () => void;
  openMenu: () => void; // the sidebar as a drawer, on narrow screens
};
const UserContext = createContext<Context>({ user: null, setUser: () => {}, recent: [], refreshRecent: () => {}, openMenu: () => {} });
export const useUser = () => useContext(UserContext);

const PUBLIC = ["/login"];
const RECENT = 15;

/** Sidebar (new diagnosis, recent sessions, account) + auth guard: every page except /login needs a session
 *  cookie (FR-12). On a wide screen the sidebar folds to icons; on a narrow one it is a drawer. */
export function Shell({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [checked, setChecked] = useState(false);
  const [recent, setRecent] = useState<SessionSummary[]>([]);
  const [open, setOpen] = useState(false);
  const closeButton = useRef<HTMLButtonElement>(null);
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
    if (open) closeButton.current?.focus();
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);

  const context = { user, setUser, recent, refreshRecent, openMenu: () => setOpen(true) };
  if (isPublic) {
    return (
      <UserContext.Provider value={context}>
        <main>{children}</main>
      </UserContext.Provider>
    );
  }
  const nav = (href: string, label: string, Icon: typeof Plus) => (
    <Link href={href} className="nav-item" data-tip={label} data-tip-side="right" aria-current={path === href ? "page" : undefined}>
      <Icon size={18} strokeWidth={1.75} aria-hidden />
      <span>{label}</span>
    </Link>
  );
  return (
    <UserContext.Provider value={context}>
      <div className={open ? "app drawer-open" : "app"}>
        <a href="#main" className="skip">
          Đến nội dung chính
        </a>
        <aside className="sidebar" aria-label="Thanh điều hướng">
          <div className="sidebar-head">
            <Link href="/" className="brand" aria-label="AMA, trang đầu">
              <Dial size={30} />
              <span>AMA</span>
            </Link>
            <IconButton label="Thu gọn hoặc mở rộng" icon={PanelLeft} side="right" className="collapse" onClick={() => setCollapsed(!isCollapsed())} />
            <button ref={closeButton} type="button" className="icon-btn close" aria-label="Đóng menu" onClick={() => setOpen(false)}>
              <X size={20} aria-hidden />
            </button>
          </div>
          <nav aria-label="Trang">
            <Link href="/" className="nav-item new" data-tip="Chẩn đoán mới" data-tip-side="right" aria-current={path === "/" ? "page" : undefined}>
              <Plus size={18} strokeWidth={2.2} aria-hidden />
              <span>Chẩn đoán mới</span>
            </Link>
            {nav("/sessions", "Lịch sử chẩn đoán", History)}
            {nav("/work-orders", "Phiếu công việc", ClipboardList)}
          </nav>
          <nav className="recent" aria-label="Phiên gần đây">
            {groups(recent).map(([label, items]) => (
              <section key={label}>
                <h2>{label}</h2>
                {items.map((s) => (
                  <Link
                    key={s.session_id}
                    href={`/sessions/${s.session_id}`}
                    className="nav-item"
                    title={s.title}
                    aria-current={path.startsWith(`/sessions/${s.session_id}`) ? "page" : undefined}
                  >
                    <DeviceIcon category={s.slots.category_id} size={16} strokeWidth={1.6} />
                    <span>{s.title.replace("mã lỗi ", "")}</span>
                  </Link>
                ))}
              </section>
            ))}
          </nav>
          {user && <Account user={user} onLeave={() => setUser(null)} />}
        </aside>
        <div className="scrim" onClick={() => setOpen(false)} />
        <div className="content" inert={open}>
          <header className="topbar">
            <IconButton label="Mở menu" icon={Menu} side="right" aria-expanded={open} onClick={() => setOpen(true)} />
            <Link href="/" className="brand">
              <Dial size={26} />
              <span>AMA</span>
            </Link>
            <Link href="/" className="icon-btn" aria-label="Chẩn đoán mới">
              <Plus size={21} aria-hidden />
            </Link>
          </header>
          <main id="main">{user ? children : <PageSkeleton />}</main>
        </div>
      </div>
      <Toaster />
    </UserContext.Provider>
  );
}

const THEMES = [
  { id: "system" as Theme, label: "Theo máy", icon: <Monitor size={15} aria-hidden /> },
  { id: "light" as Theme, label: "Sáng", icon: <Sun size={15} aria-hidden /> },
  { id: "dark" as Theme, label: "Tối", icon: <Moon size={15} aria-hidden /> },
];

function Account({ user, onLeave }: { user: User; onLeave: () => void }) {
  const router = useRouter();
  const [theme, show] = useState<Theme>("system");
  useEffect(() => show(getTheme()), []);

  function leave() {
    onLeave();
    router.replace("/login");
  }
  return (
    <>
      <button type="button" className="account" popoverTarget="account-menu" aria-label={`Tài khoản ${user.email}`}>
        <span className="avatar" aria-hidden>
          {user.email[0].toUpperCase()}
        </span>
        <span className="email">{user.email}</span>
        <ChevronsUpDown size={15} aria-hidden />
      </button>
      <div id="account-menu" popover="auto" className="menu account-menu">
        <p className="menu-title">Giao diện</p>
        <Tabs
          label="Giao diện"
          items={THEMES}
          value={theme}
          onChange={(t) => {
            setTheme(t);
            show(t);
          }}
        />
        <hr />
        <button type="button" className="menu-item" onClick={() => api.POST("/auth/logout").then(leave)}>
          <LogOut size={16} aria-hidden /> Đăng xuất
        </button>
        <Confirm
          trigger={(ask) => (
            <button type="button" className="menu-item danger" onClick={ask}>
              <UserX size={16} aria-hidden /> Xóa tài khoản
            </button>
          )}
          title="Xóa tài khoản?"
          body="Toàn bộ lịch sử chẩn đoán, ảnh và phiếu công việc sẽ bị xóa theo. Không thể hoàn tác."
          action="Xóa tài khoản"
          onConfirm={async () => {
            await ok(api.DELETE("/auth/me"));
            leave();
          }}
        />
      </div>
    </>
  );
}

export function PageSkeleton() {
  return (
    <div className="page">
      <Skeleton />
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
