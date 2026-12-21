"use client";

import { Check, Eye, EyeOff } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent, type InputHTMLAttributes } from "react";
import { Appliance } from "@/components/Appliance";
import { Dial } from "@/components/icons";
import { useUser } from "@/components/Shell";
import { Button, Field, IconButton, Notice, PageTitle } from "@/components/ui";
import { api, ok } from "@/lib/api";
import { safeNext } from "@/lib/safe-next";

const MIN = 8; // the API's shortest password
type Name = "email" | "password";
const problemOf = (input: HTMLInputElement): string | undefined => {
  if (!input.value) return input.name === "email" ? "Hãy nhập email của bạn" : "Hãy nhập mật khẩu";
  if (input.name === "email") return input.validity.typeMismatch ? "Email chưa đúng dạng, ví dụ: ten@gmail.com" : undefined;
  return input.value.length < MIN ? `Mật khẩu có ít nhất ${MIN} ký tự` : undefined;
};

function LoginForm() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [error, setError] = useState<string | null>(null);
  const [wrong, setWrong] = useState<Partial<Record<Name, string>>>({});
  const [longEnough, setLongEnough] = useState(false);
  const [busy, setBusy] = useState(false);
  const { user, setUser } = useUser();
  const router = useRouter();
  const query = useSearchParams();
  const next = query.get("next");

  useEffect(() => {
    if (user) router.replace(safeNext(next, location.origin)); // just signed in, or was already
  }, [user, next, router]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const inputs = [...e.currentTarget.querySelectorAll("input")];
    setError(null);
    setWrong(Object.fromEntries(inputs.map((i) => [i.name, problemOf(i)])));
    const first = inputs.find(problemOf);
    if (first) return first.focus();
    const [email, password] = inputs.map((i) => i.value);
    const body = { email, password };
    setBusy(true);
    try {
      setUser(await ok(login ? api.POST("/auth/login", { body }) : api.POST("/auth/register", { body })));
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }
  /** A field marked as wrong is checked again while it is being corrected, not before the first try. */
  const recheck = (e: FormEvent<HTMLInputElement>) => {
    const i = e.currentTarget;
    if (i.name === "password") setLongEnough(i.value.length >= MIN);
    if (wrong[i.name as Name]) setWrong({ ...wrong, [i.name]: problemOf(i) });
  };

  const login = mode === "login";
  return (
    <div className="login">
      <PageTitle>{login ? "Đăng nhập" : "Tạo tài khoản"}</PageTitle>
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
        {query.has("expired") && login && !error && <Notice>Phiên đăng nhập đã hết hạn. Đăng nhập lại để tiếp tục chỗ đang làm.</Notice>}
        <form onSubmit={submit} noValidate>
          <Field label="Email" error={wrong.email}>
            <input className="input" name="email" type="email" autoComplete="email" required maxLength={254} onInput={recheck} />
          </Field>
          <Field
            label="Mật khẩu"
            error={wrong.password}
            hint={
              !login && (
                <span className={longEnough ? "met" : undefined}>
                  {longEnough && <Check aria-hidden />} Ít nhất {MIN} ký tự
                </span>
              )
            }
          >
            <Password autoComplete={login ? "current-password" : "new-password"} onInput={recheck} />
          </Field>
          {error && (
            <Notice tone="danger" role="alert">
              {error}
            </Notice>
          )}
          <Button type="submit" variant="primary" busy={busy}>
            {login ? "Đăng nhập" : "Đăng ký"}
          </Button>
        </form>
        <p className="muted">
          {login ? "Chưa có tài khoản?" : "Đã có tài khoản?"}{" "}
          <button
            type="button"
            className="text-link"
            onClick={() => {
              setMode(login ? "register" : "login");
              setError(null);
              setWrong({});
            }}
          >
            {login ? "Đăng ký" : "Đăng nhập"}
          </button>
        </p>
      </section>
    </div>
  );
}

function Password(props: InputHTMLAttributes<HTMLInputElement>) {
  const [shown, setShown] = useState(false);
  return (
    <span className="password">
      <input className="input" name="password" type={shown ? "text" : "password"} required maxLength={128} autoCapitalize="none" spellCheck={false} {...props} />
      <IconButton label={shown ? "Ẩn mật khẩu" : "Hiện mật khẩu"} icon={shown ? EyeOff : Eye} side="left" onClick={() => setShown(!shown)} />
    </span>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
