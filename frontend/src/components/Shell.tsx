"use client";

import { Check, ChevronsUpDown, ClipboardList, History, LogOut, Menu, PanelLeft, Plus, UserX, WifiOff, Wrench, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { Dial } from "@/components/icons";
import { Badge, Confirm, IconButton, LoadError, Notice, Skeleton, Toaster } from "@/components/ui";
import { ApiError, SIGNED_OUT, api, ok, type SessionSummary, type User } from "@/lib/api";
import { forgetAll } from "@/lib/draft";
import { fmtClock, fmtDay, shownTitle, STATE_LABEL, stateTone } from "@/lib/labels";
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
const RECENT = 10; // the rest is in the history

const watchLine = (changed: () => void) => {
  for (const e of ["online", "offline"]) window.addEventListener(e, changed);
  return () => {
    for (const e of ["online", "offline"]) window.removeEventListener(e, changed);
  };
};
const useOnline = () => useSyncExternalStore(watchLine, () => navigator.onLine, () => true);

/** Sidebar (new diagnosis, recent sessions, account) + auth guard: every page except /login needs a session
 *  cookie (FR-12). On a wide screen the sidebar folds to icons; on a narrow one it is a drawer. */
export function Shell({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [account, setAccount] = useState<"checking" | "known" | "expired" | Error>("checking"); // Error: could not ask
  const [recent, setRecent] = useState<SessionSummary[]>([]);
  const [open, setOpen] = useState(false);
  const closeButton = useRef<HTMLButtonElement>(null);
  const path = usePathname();
  const router = useRouter();
  const isPublic = PUBLIC.includes(path);
  const online = useOnline();

  const refreshRecent = useCallback(() => {
    ok(api.GET("/sessions", { params: { query: { page: 1, page_size: RECENT } } })).then(
      (p) => setRecent(p.items),
      () => {},
    );
  }, []);
  const whoAmI = useCallback(() => {
    setAccount("checking");
    ok(api.GET("/auth/me")).then(
      (u) => {
        setUser(u);
        setAccount("known");
      },
      // only a 401 means "signed out": a server that is down must not ask for the password again
      (e) => setAccount(e instanceof ApiError && e.status === 401 ? "known" : e),
    );
  }, []);
  useEffect(whoAmI, [whoAmI]);
  useEffect(() => {
    const ended = () => {
      setUser(null);
      setRecent([]);
      setAccount((a) => (a === "known" ? "expired" : a));
    };
    window.addEventListener(SIGNED_OUT, ended);
    return () => window.removeEventListener(SIGNED_OUT, ended);
  }, []);
  useEffect(() => {
    if (user || isPublic || (account !== "known" && account !== "expired")) return;
    router.replace(`/login?next=${encodeURIComponent(path)}${account === "expired" ? "&expired=1" : ""}`);
  }, [account, user, isPublic, path, router]);
  const last = useRef<string>(undefined);
  useEffect(() => {
    if (!user) return;
    if (last.current && last.current !== user.user_id) forgetAll();
    last.current = user.user_id;
  }, [user]);
  useEffect(() => {
    if (online && account instanceof Error) whoAmI();
  }, [online]); // only when the connection returns
  useEffect(() => {
    setOpen(false);
    if (user) refreshRecent();
  }, [path, user, refreshRecent]);
  useEffect(() => {
    if (!open) return;
    const opener = document.activeElement as HTMLElement | null;
    closeButton.current?.focus();
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", close);
    // Android: the Back button closes the drawer instead of leaving the page (native dialogs do this by themselves)
    const Watcher = (globalThis as { CloseWatcher?: new () => { onclose: () => void; destroy: () => void } }).CloseWatcher;
    const back = Watcher && new Watcher();
    if (back) back.onclose = () => setOpen(false);
    return () => {
      window.removeEventListener("keydown", close);
      back?.destroy();
      requestAnimationFrame(() => opener?.focus?.());
    };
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
      <Icon aria-hidden />
      <span>{label}</span>
    </Link>
  );
  const tab = (href: string, label: string, Icon: typeof Plus, here: boolean) => (
    <Link href={href} aria-current={here ? "page" : undefined}>
      <Icon aria-hidden />
      {label}
    </Link>
  );
  return (
    <UserContext.Provider value={context}>
      <div className={`app${open ? " drawer-open" : ""}${online ? "" : " offline"}`}>
        <a href="#main" className="skip">
          Đến nội dung chính
        </a>
        <p className="offline-bar" role="status">
          {!online && (
            <>
              <WifiOff aria-hidden /> Mất mạng. Nội dung bạn đang gõ vẫn còn trên trang.
            </>
          )}
        </p>
        <aside className="sidebar" aria-label="Thanh điều hướng">
          <div className="sidebar-head">
            <Link href="/" className="brand" aria-label="AMA, trang đầu">
              <Dial size={24} /> AMA
            </Link>
            <IconButton label="Thu gọn hoặc mở rộng" icon={PanelLeft} side="right" className="collapse" onClick={() => setCollapsed(!isCollapsed())} />
            <button ref={closeButton} type="button" className="icon-btn close" aria-label="Đóng menu" onClick={() => setOpen(false)}>
              <X aria-hidden />
            </button>
          </div>
          <Link href="/" className="nav-item new" data-tip="Chẩn đoán mới" data-tip-side="right" aria-current={path === "/" ? "page" : undefined}>
            <Plus aria-hidden />
            <span>Chẩn đoán mới</span>
          </Link>
          <nav className="recent" aria-label="Phiên gần đây">
            {recent.length > 0 && (
              <h2>Gần đây</h2>
            )}
            {recent.map((s) => (
              <Link
                key={s.session_id}
                href={`/sessions/${s.session_id}`}
                className="nav-item"
                title={s.title}
                aria-current={path.startsWith(`/sessions/${s.session_id}`) ? "page" : undefined}
              >
                <Badge tone={stateTone(s.state)}>
                  <span className="sr-only">{STATE_LABEL[s.state]}:</span>
                </Badge>
                <span>{shownTitle(s.title).replace("mã lỗi ", "")}</span>
                <time dateTime={s.updated_at}>{isToday(s.updated_at) ? fmtClock(s.updated_at) : fmtDay(s.updated_at)}</time>
              </Link>
            ))}
          </nav>
          <nav className="places" aria-label="Trang">
            {nav("/sessions", "Lịch sử chẩn đoán", History)}
            {nav("/work-orders", "Phiếu công việc", ClipboardList)}
          </nav>
          {user && <Account user={user} />}
        </aside>
        <div className="scrim" onClick={() => setOpen(false)} />
        <div className="content" inert={open}>
          <header className="topbar">
            <IconButton label="Mở menu" icon={Menu} side="right" aria-expanded={open} onClick={() => setOpen(true)} />
            <Link href="/" className="brand" aria-label="AMA, trang đầu">
              <Dial size={22} /> AMA
            </Link>
          </header>
          <main id="main">{user ? children : account instanceof Error ? <LoadError error={account} title="Chưa mở được AMA" onRetry={whoAmI} /> : <PageSkeleton />}</main>
          {/* phones: the three pages under the thumb. A conversation has its message box there instead */}
          <nav className="tabbar" aria-label="Chuyển trang">
            {tab("/", "Chẩn đoán", Wrench, path === "/")}
            {tab("/sessions", "Lịch sử", History, path.startsWith("/sessions"))}
            {tab("/work-orders", "Phiếu", ClipboardList, path.startsWith("/work-orders"))}
          </nav>
        </div>
      </div>
      <Toaster />
    </UserContext.Provider>
  );
}

const THEMES = [
  ["system", "Theo máy"],
  ["light", "Sáng"],
  ["dark", "Tối"],
] as const;

/** A new document, not a route change: nothing of this user stays in memory, and the browser's Back button cannot
 *  bring their pages back on a shared computer. */
function leave() {
  forgetAll();
  document.body.hidden = true;
  window.addEventListener("pageshow", () => location.reload());
  location.replace("/login");
}

function Account({ user }: { user: User }) {
  const [theme, show] = useState<Theme>("system");
  const [error, setError] = useState<string | null>(null);
  useEffect(() => show(getTheme()), []);
  return (
    <>
      <button type="button" className="account" popoverTarget="account-menu" aria-label={`Tài khoản ${user.email}`}>
        <span className="avatar" aria-hidden>
          {user.email[0].toUpperCase()}
        </span>
        <span className="email">{user.email}</span>
        <ChevronsUpDown aria-hidden />
      </button>
      <div id="account-menu" popover="auto" className="menu account-menu">
        <p className="menu-title">Giao diện</p>
        {THEMES.map(([id, label]) => (
          <button
            key={id}
            type="button"
            className="menu-item"
            aria-pressed={theme === id}
            onClick={() => {
              setTheme(id);
              show(id);
            }}
          >
            {label}
            {theme === id && <Check aria-hidden />}
          </button>
        ))}
        <hr />
        <button type="button" className="menu-item" onClick={() => ok(api.POST("/auth/logout")).then(leave, (e) => setError(e.message))}>
          <LogOut aria-hidden /> Đăng xuất
        </button>
        {error && <Notice tone="danger" role="alert">{error}</Notice>}
        <Confirm
          trigger={(ask) => (
            <button type="button" className="menu-item danger" onClick={ask}>
              <UserX aria-hidden /> Xóa tài khoản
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

/** The page that is coming, by its address. */
export function PageSkeleton() {
  const path = usePathname();
  const of = path === "/" ? "start" : /\/summary$|^\/work-orders\/./.test(path) ? "report" : /^\/sessions\/./.test(path) ? "session" : "list";
  return (
    <div className={{ session: "", start: "", list: "page", report: "page wide" }[of]}>
      <title>AMA · Trợ lý sửa chữa thiết bị</title>
      <Skeleton of={of} />
    </div>
  );
}

const isToday = (iso: string) => new Date(iso).toDateString() === new Date().toDateString();
