"use client";

import { ArrowUp } from "lucide-react";
import type { FormEvent, KeyboardEvent, ReactNode, Ref } from "react";

type Props = {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  busy?: boolean;
  canSend?: boolean; // default: there is some text
  placeholder: string;
  tools?: ReactNode; // left side of the bottom row
  panel?: ReactNode; // opened above the text (photo, device)
  inputRef?: Ref<HTMLTextAreaElement>;
};

/** Message box: Enter sends, Shift+Enter breaks the line. */
export function Composer({ value, onChange, onSubmit, busy, canSend, placeholder, tools, panel, inputRef }: Props) {
  const ready = !busy && (canSend ?? value.trim() !== "");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (ready) onSubmit();
  };
  const keys = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    // isComposing: Enter that ends a word of a Vietnamese input method must not send the message
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) submit(e);
  };
  return (
    <form className="composer" onSubmit={submit}>
      {panel && <div className="composer-panel">{panel}</div>}
      <textarea
        ref={inputRef}
        aria-label="Tin nhắn"
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={keys}
        rows={1}
        maxLength={2000}
      />
      <div className="composer-bar">
        <div className="tools">{tools}</div>
        <button type="submit" className="send" aria-label="Gửi" disabled={!ready}>
          <ArrowUp size={20} aria-hidden />
        </button>
      </div>
    </form>
  );
}
