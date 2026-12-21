"use client";

import { ArrowUp, ImagePlus } from "lucide-react";
import { useEffect, useRef, useState, type DragEvent, type FormEvent, type KeyboardEvent, type ReactNode, type RefObject } from "react";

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
const isPhoto = (f: File) => f.type.startsWith("image/");

/** Message box: Enter sends, Shift+Enter breaks the line; grows with the text; takes a dropped or pasted photo. */
export function Composer({ value, onChange, onSubmit, onPhoto, busy, placeholder, tools, panel, tall, inputRef }: Props) {
  const own = useRef<HTMLTextAreaElement>(null);
  const box = inputRef ?? own;
  const [over, setOver] = useState(false);
  const ready = !busy && value.trim() !== "";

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
  const take = (files: FileList) => {
    const photo = [...files].find(isPhoto);
    if (photo && !busy) onPhoto?.(photo);
    return Boolean(photo);
  };
  const drag = onPhoto && {
    onDragOver: (e: DragEvent) => {
      if (![...e.dataTransfer.types].includes("Files")) return;
      e.preventDefault();
      setOver(true);
    },
    onDragLeave: (e: DragEvent) => !e.currentTarget.contains(e.relatedTarget as Node) && setOver(false),
    onDrop: (e: DragEvent) => {
      e.preventDefault();
      setOver(false);
      take(e.dataTransfer.files);
    },
  };
  return (
    <form className={tall ? "composer tall" : "composer"} onSubmit={submit} {...drag}>
      {panel && <div className="composer-panel">{panel}</div>}
      <div className="composer-row">
        <textarea
          ref={box}
          aria-label="Tin nhắn"
          placeholder={placeholder}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={keys}
          onPaste={(e) => onPhoto && e.clipboardData.files.length > 0 && take(e.clipboardData.files) && e.preventDefault()}
          rows={1}
          maxLength={2000}
          enterKeyHint="send"
        />
        <div className="composer-tools">{tools}</div>
        <button type="submit" className="send" aria-label="Gửi" disabled={!ready}>
          <ArrowUp size={20} strokeWidth={2.2} aria-hidden />
        </button>
      </div>
      {over && (
        <div className="drop">
          <ImagePlus size={20} aria-hidden /> Thả ảnh vào đây
        </div>
      )}
    </form>
  );
}
