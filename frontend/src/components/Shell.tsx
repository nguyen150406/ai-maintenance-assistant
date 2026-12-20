"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ok, type User } from "@/lib/api";

const UserContext = createContext<{ user: User | null; setUser: (u: User | null) => void }>({
  user: null,
  setUser: () => {},
});
export const useUser = () => useContext(UserContext);

const PUBLIC = ["/login"];

/** Header + auth guard: every page except /login needs a session cookie (FR-12). */
export function Shell({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [checked, setChecked] = useState(false);
  const path = usePathname();
  const router = useRouter();
  const isPublic = PUBLIC.includes(path);

  useEffect(() => {
    ok(api.GET("/auth/me"))
      .then(setUser, () => setUser(null))
      .finally(() => setChecked(true));
  }, []);
  useEffect(() => {
    if (checked && !user && !isPublic) router.replace(`/login?next=${encodeURIComponent(path)}`);
  }, [checked, user, isPublic, path, router]);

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

  return (
    <UserContext.Provider value={{ user, setUser }}>
      <header className="top">
        <Link href="/" className="brand">
          🔧 Trợ lý sửa chữa
        </Link>
        {user && (
          <nav>
            <Link href="/">Chẩn đoán mới</Link>
            <Link href="/sessions">Lịch sử</Link>
            <Link href="/work-orders">Phiếu công việc</Link>
            <details className="account">
              <summary>{user.email}</summary>
              <button type="button" onClick={logout}>
                Đăng xuất
              </button>
              <button type="button" className="danger" onClick={deleteAccount}>
                Xóa tài khoản
              </button>
            </details>
          </nav>
        )}
      </header>
      <main>{isPublic || user ? children : <p className="muted">Đang tải…</p>}</main>
    </UserContext.Provider>
  );
}
