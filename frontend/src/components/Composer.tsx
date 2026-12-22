"use client";

import { ArrowUp, ImagePlus } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent, type ClipboardEvent, type ReactNode, type RefObject } from "react";

type Props = {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  onPhoto?: (file: File) => void; // a photo dropped on or pasted into the box
  busy?: boolean;
  placeholder: string;
  tools?: ReactNode; // photo, device
  panel?: ReactNode; // opened above the text (photo, device)
  tall?: boolean; // start page: the text has its own row
  inputRef?: RefObject<HTMLTextAreaElement | null>;
};
const LIMIT = 2000; // the API's limit for one message
const withFiles = (e: DragEvent) => Boolean(e.dataTransfer?.types.includes("Files"));

/** Message box: Enter sends, Shift+Enter breaks the line; grows with the text; takes a dropped or pasted photo. */
export function Composer({ value, onChange, onSubmit, onPhoto, busy, placeholder, tools, panel, tall, inputRef }: Props) {
  const own = useRef<HTMLTextAreaElement>(null);
  const box = inputRef ?? own;
  const [over, setOver] = useState(false);
  const ready = !busy && value.trim() !== "";
  const left = LIMIT - value.length;
  const long = value.length > 40 || value.includes("\n"); // the text takes the full width, the tools go below it

  useEffect(() => {
    // Browsers without `field-sizing: content` get the height from here.
    const el = box.current;
    if (!el || globalThis.CSS?.supports?.("field-sizing", "content")) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [value, box]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (ready) onSubmit();
  };
  const keys = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    // isComposing: Enter that ends a word of a Vietnamese input method must not send the message
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
  };
  const drop = useRef<(f: File) => void>(undefined);
  drop.current = busy ? undefined : onPhoto;
  useEffect(() => {
    // Anywhere on the page: a photo that misses the box would otherwise replace the page in the browser.
    const on = {
      dragover: (e: DragEvent) => {
        if (!withFiles(e)) return;
        e.preventDefault();
        setOver(Boolean(drop.current));
      },
      dragleave: (e: DragEvent) => !e.relatedTarget && setOver(false),
      drop: (e: DragEvent) => {
        if (!withFiles(e)) return;
        e.preventDefault();
        setOver(false);
        const file = e.dataTransfer?.files[0];
        if (file) drop.current?.(file);
      },
    };
    const all = Object.entries(on) as [keyof typeof on, (e: DragEvent) => void][];
    all.forEach(([name, fn]) => window.addEventListener(name, fn));
    return () => all.forEach(([name, fn]) => window.removeEventListener(name, fn));
  }, []);
  const paste = (e: ClipboardEvent<HTMLTextAreaElement>) => {
    // A copied table cell comes as text, HTML and a picture of it: the text is what was meant. (A copied image file
    // comes with its name as plain text only.)
    const cell = ["text/plain", "text/html"].every((t) => e.clipboardData.types.includes(t));
    const file = [...e.clipboardData.files].find((f) => f.type.startsWith("image/"));
    if (!file || !onPhoto || busy || cell) return;
    e.preventDefault();
    onPhoto(file);
  };
  return (
    <form className={`composer${tall ? " tall" : ""}${long ? " long" : ""}`} onSubmit={submit}>
      {panel && <div className="composer-panel">{panel}</div>}
      <div className="composer-row">
        <textarea
          ref={box}
          aria-label="Tin nhắn"
          placeholder={placeholder}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={keys}
          onPaste={paste}
          rows={1}
          maxLength={LIMIT}
          enterKeyHint="send"
        />
        <div className="composer-tools">{tools}</div>
        <button type="submit" className="send" aria-label="Gửi" disabled={!ready}>
          <ArrowUp aria-hidden />
        </button>
      </div>
      {left <= 200 && (
        <p className="count" role={left <= 0 ? "alert" : undefined}>
          {left > 0 ? `Còn ${left} ký tự` : `Đã đủ ${LIMIT} ký tự. Phần gõ thêm không được nhận.`}
        </p>
      )}
      {over && (
        <div className="drop">
          <ImagePlus aria-hidden /> Thả ảnh vào đây
        </div>
      )}
    </form>
  );
}
