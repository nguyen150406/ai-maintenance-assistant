"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { Drum } from "@/components/icons";
import { useUser } from "@/components/Shell";
import { api, ok } from "@/lib/api";

function LoginForm() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { setUser } = useUser();
  const router = useRouter();
  const next = useSearchParams().get("next");

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const body = { email: String(f.get("email")), password: String(f.get("password")) };
    setBusy(true);
    setError(null);
    try {
      const user = await ok(
        mode === "login" ? api.POST("/auth/login", { body }) : api.POST("/auth/register", { body }),
      );
      setUser(user);
      router.replace(next?.startsWith("/") && !next.startsWith("//") ? next : "/");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="login">
      <Drum size={44} />
      <h1>{mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}</h1>
      <p className="muted">Trợ lý sửa chữa thiết bị gia dụng: máy giặt, máy lạnh, tủ lạnh và tivi.</p>
      <form onSubmit={submit}>
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required maxLength={254} />
        </label>
        <label>
          Mật khẩu
          <input
            name="password"
            type="password"
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            required
            minLength={8}
            maxLength={128}
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={busy}>
          {mode === "login" ? "Đăng nhập" : "Đăng ký"}
        </button>
      </form>
      <button type="button" className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Chưa có tài khoản? Đăng ký" : "Đã có tài khoản? Đăng nhập"}
      </button>
    </section>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
