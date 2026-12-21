"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { Appliance } from "@/components/Appliance";
import { Dial } from "@/components/icons";
import { useUser } from "@/components/Shell";
import { Button, Field, Notice } from "@/components/ui";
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

  const login = mode === "login";
  return (
    <div className="login">
      <section className="plate on-plate">
        <p className="brand">
          <Dial size={26} />
          <span>AMA</span>
        </p>
        <div className="family">
          {["refrigerator", "washer", "television", "air_conditioner"].map((c) => (
            <Appliance key={c} category={c} code={c === "washer" ? "5C" : undefined} />
          ))}
        </div>
        <div>
          <h2>
            Tìm nguyên nhân. Sửa từng bước.
            <br />
            Biết lúc nào nên dừng.
          </h2>
          <p>Trợ lý sửa chữa cho máy giặt, máy lạnh, tủ lạnh và tivi. Mỗi hướng dẫn đều kèm tài liệu gốc để bạn đối chiếu.</p>
        </div>
      </section>
      <section className="login-form">
        <h1>{login ? "Đăng nhập" : "Tạo tài khoản"}</h1>
        <form onSubmit={submit}>
          <Field label="Email">
            <input className="input" name="email" type="email" autoComplete="email" required maxLength={254} />
          </Field>
          <Field label="Mật khẩu" hint={login ? undefined : "Ít nhất 8 ký tự"}>
            <input
              className="input"
              name="password"
              type="password"
              autoComplete={login ? "current-password" : "new-password"}
              required
              minLength={8}
              maxLength={128}
            />
          </Field>
          {error && (
            <Notice tone="danger" role="alert">
              {error}
            </Notice>
          )}
          <Button type="submit" variant="primary" disabled={busy}>
            {login ? "Đăng nhập" : "Đăng ký"}
          </Button>
        </form>
        <p className="muted">
          {login ? "Chưa có tài khoản?" : "Đã có tài khoản?"}{" "}
          <button type="button" className="text-link" onClick={() => setMode(login ? "register" : "login")}>
            {login ? "Đăng ký" : "Đăng nhập"}
          </button>
        </p>
      </section>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
