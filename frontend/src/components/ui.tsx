"use client";

import { ChevronDown, CircleAlert, CircleCheck, CloudOff, Info, Search, SearchX, TriangleAlert, X, type LucideIcon } from "lucide-react";
import { cloneElement, useCallback, useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type InputHTMLAttributes, type PointerEvent, type ReactElement, type ReactNode, type SelectHTMLAttributes } from "react";
import { ApiError } from "@/lib/api";

/** AMA's reusable parts. Styles: src/styles/ui.css. Rules: frontend/DESIGN.md. */

export type Tone = "neutral" | "active" | "ok" | "warn" | "danger";
type Variant = "primary" | "secondary" | "ghost" | "danger" | "stop";

/** For links that look like buttons: <Link className={btn("primary")}>. */
export const btn = (variant: Variant = "secondary", extra = "") => `btn btn-${variant} ${extra}`.trim();

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; busy?: boolean };
/** `busy`: its action is running. The button keeps its size, its words and the focus, and ignores more presses. */
export function Button({ variant = "secondary", className, busy, onClick, ...rest }: ButtonProps) {
  return (
    <button
      type="button"
      className={btn(variant, className)}
      aria-busy={busy || undefined}
      aria-disabled={busy || undefined}
      onClick={busy ? (e) => e.preventDefault() : onClick}
      {...rest}
    />
  );
}

type IconButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "aria-label"> & {
  label: string;
  icon: LucideIcon;
  side?: "top" | "right" | "left"; // of the tooltip; default below
};
export function IconButton({ label, icon: Icon, side, className = "", ...rest }: IconButtonProps) {
  return (
    <button type="button" aria-label={label} data-tip={label} data-tip-side={side} className={`icon-btn ${className}`} {...rest}>
      <Icon aria-hidden />
    </button>
  );
}

type Control = { id?: string; "aria-invalid"?: boolean; "aria-describedby"?: string };
/** Label, one form control, and one line below it: the hint, or what is wrong. */
export function Field({ label, hint, error, children }: { label: string; hint?: ReactNode; error?: string; children: ReactElement<Control> }) {
  const id = useId();
  const note = error ?? hint;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {cloneElement(children, { id, "aria-invalid": error ? true : undefined, "aria-describedby": note ? `${id}-note` : undefined })}
      {note && (
        <small id={`${id}-note`} className={error ? "wrong" : undefined}>
          {note}
        </small>
      )}
    </div>
  );
}
export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <span className="select">
      <select className="input" {...props} />
      <ChevronDown aria-hidden />
    </span>
  );
}
export function SearchField(props: InputHTMLAttributes<HTMLInputElement> & { "aria-label": string }) {
  return (
    <div className="search">
      <Search aria-hidden />
      <input type="search" className="input" {...props} />
    </div>
  );
}

type Tab<T extends string> = { id: T; label: string; count?: number };
export function Tabs<T extends string>({ label, items, value, onChange }: { label: string; items: Tab<T>[]; value: T | null; onChange: (id: T) => void }) {
  return (
    <div className="tabs" role="group" aria-label={label}>
      {items.map((t) => (
        <button key={t.id} type="button" aria-pressed={value === t.id} onClick={() => onChange(t.id)}>
          {t.label}
          {t.count !== undefined && <span className="n">{t.count}</span>}
        </button>
      ))}
    </div>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`badge tone-${tone}`}>{children}</span>;
}

const NOTICE_ICON = { info: Info, warn: TriangleAlert, danger: CircleAlert, ok: CircleCheck };
export function Notice({ tone = "info", role, children }: { tone?: keyof typeof NOTICE_ICON; role?: "alert" | "status"; children: ReactNode }) {
  const Icon = NOTICE_ICON[tone];
  return (
    <div className={`notice tone-${tone}`} role={role}>
      <Icon aria-hidden />
      <div>{children}</div>
    </div>
  );
}

type EmptyProps = { icon?: LucideIcon; art?: ReactNode; title: string; inline?: boolean; children?: ReactNode; action?: ReactNode };
/** What is missing and what to do next. `inline`: inside a page that has its own h1. `art`: a drawing in place of the icon. */
export function EmptyState({ icon: Icon, art, title, inline, children, action }: EmptyProps) {
  const Title = inline ? "h2" : "h1";
  return (
    <div className="empty">
      {!inline && <PageTitle>{title}</PageTitle>}
      {Icon && <Icon aria-hidden />}
      {art}
      <Title>{title}</Title>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

/** A page that could not be loaded. `title` and `back` are for something that does not exist (any more); a lost
 *  connection or a server fault offers to try again. */
export function LoadError({ error, title, back, onRetry }: { error: Error; title: string; back?: ReactNode; onRetry: () => void }) {
  const gone = error instanceof ApiError && [400, 403, 404, 409, 422].includes(error.status);
  return (
    <EmptyState icon={gone ? SearchX : CloudOff} title={gone ? title : "Chưa tải được trang này"} action={gone && back ? back : <Button onClick={onRetry}>Thử lại</Button>}>
      {error.message}
    </EmptyState>
  );
}

/** Name of the browser tab, also read out when the page changes. React puts it in <head>. */
export const PageTitle = ({ children }: { children: string }) => <title>{`${children} · AMA`}</title>;

/** After the focused thing was removed: focus the page title, so the keyboard and a screen reader keep their place. */
export const focusTitle = () =>
  requestAnimationFrame(() => {
    const h1 = document.querySelector<HTMLElement>("main h1");
    h1?.setAttribute("tabindex", "-1");
    h1?.focus();
  });

const Rows = ({ of }: { of: string[] }) => of.map((c, i) => (/\d/.test(c) ? <i key={i} style={{ width: `${c}%` }} /> : <i key={i} className={c} />));
/** Where the page will be, while it loads: a session, a list, a hand-off sheet or the start page. */
export function Skeleton({ of }: { of: "session" | "list" | "report" | "start" }) {
  return (
    <div className={`skeleton sk-${of}`} role="status" aria-label="Đang tải">
      {of === "session" && (
        <header>
          <i className="plate-sk" />
          <div>
            <i className="title" />
            <Rows of={["30"]} />
          </div>
        </header>
      )}
      <Rows of={{ session: ["bubble block", "96", "88", "block"], list: ["title", "bar", "row", "row", "row", "row", "row"], report: ["title", "block"], start: ["title", "50", "block"] }[of]} />
    </div>
  );
}

type DialogProps = { open: boolean; onClose: () => void; title: string; sheet?: "photo"; children: ReactNode };
/** Native modal dialog: focus is trapped, Escape and a click outside close it. `sheet="photo"`: one large picture, from
 *  below on phones, where its head can be pulled down. */
export function Dialog({ open, onClose, title, sheet, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  // close() before React removes the element: that is what gives the focus back to the button that opened it
  const show = useCallback((el: HTMLDialogElement) => {
    ref.current = el;
    el.showModal?.();
    return () => el.close?.();
  }, []);
  if (!open) return null;
  return (
    <dialog ref={show} className={sheet ? "sheet photo-view" : "dialog"} aria-labelledby={id} onClose={onClose} onClick={(e) => e.target === ref.current && !inside(e.currentTarget, e) && onClose()}>
      {sheet ? (
        <div className="sheet-head" {...pullDown(ref, onClose)}>
          <h2 id={id}>{title}</h2>
          <IconButton label="Đóng" icon={X} side="left" onClick={onClose} />
        </div>
      ) : (
        <h2 id={id}>{title}</h2>
      )}
      {children}
    </dialog>
  );
}
/** On phones the sheet comes from below and can be pulled back down by its head; a short pull springs back. */
function pullDown(ref: { current: HTMLDialogElement | null }, onClose: () => void) {
  const pulled = (e: PointerEvent) => Math.max(0, e.clientY - Number(ref.current?.dataset.from));
  const held = (e: PointerEvent) => e.currentTarget.hasPointerCapture?.(e.pointerId);
  const release = () => ref.current?.style.removeProperty("translate");
  return {
    onPointerDown: (e: PointerEvent) => {
      if (e.pointerType === "mouse" || !matchMedia("(max-width: 40rem)").matches || (e.target as Element).closest("button")) return;
      ref.current!.dataset.from = String(e.clientY);
      e.currentTarget.setPointerCapture(e.pointerId);
    },
    onPointerMove: (e: PointerEvent) => held(e) && ref.current?.style.setProperty("translate", `0 ${pulled(e)}px`),
    onPointerUp: (e: PointerEvent) => held(e) && (pulled(e) > 90 ? onClose() : release()),
    onPointerCancel: release,
  };
}
const inside = (el: Element, e: { clientX: number; clientY: number }) => {
  const r = el.getBoundingClientRect();
  return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
};

type ConfirmProps = { trigger: (ask: () => void) => ReactNode; title: string; body: string; action: string; variant?: "stop" | "primary"; onConfirm: () => Promise<void> };
/** A step that cannot be undone: names what is lost, and the button names the action. */
export function Confirm({ trigger, title, body, action, variant = "stop", onConfirm }: ConfirmProps) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function run() {
    setBusy(true);
    setError(null);
    try {
      await onConfirm();
      setOpen(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const ask = () => {
    setError(null);
    setOpen(true);
  };
  return (
    <>
      {trigger(ask)}
      <Dialog open={open} onClose={() => setOpen(false)} title={title}>
        <p>{body}</p>
        {error && <Notice tone="danger" role="alert">{error}</Notice>}
        <div className="dialog-actions">
          <Button onClick={() => setOpen(false)}>{variant === "stop" ? "Giữ lại" : "Để sau"}</Button>
          <Button variant={variant} busy={busy} onClick={run}>{action}</Button>
        </div>
      </Dialog>
    </>
  );
}

const TOAST = "ama-toast";
/** A short confirmation that something was done. Errors stay on the page, next to their cause. */
export const toast = (message: string) => window.dispatchEvent(new CustomEvent(TOAST, { detail: message }));
export function Toaster() {
  const ref = useRef<HTMLDivElement>(null);
  const [text, setText] = useState("");
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    const show = (e: Event) => {
      setText((e as CustomEvent<string>).detail);
      ref.current?.hidePopover?.();
      ref.current?.showPopover?.();
      clearTimeout(timer);
      timer = setTimeout(() => ref.current?.hidePopover?.(), 2800);
    };
    window.addEventListener(TOAST, show);
    return () => {
      clearTimeout(timer);
      window.removeEventListener(TOAST, show);
    };
  }, []);
  return (
    <div ref={ref} popover="manual" className="toast" role="status">
      {text}
    </div>
  );
}
