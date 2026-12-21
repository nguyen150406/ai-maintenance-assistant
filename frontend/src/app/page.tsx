"use client";

import { ArrowRight, Check, ImagePlus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Appliance, DeviceTile } from "@/components/Appliance";
import { Composer } from "@/components/Composer";
import { PHOTO_TYPES } from "@/components/PhotoUpload";
import { useUser } from "@/components/Shell";
import { Thinking } from "@/components/Thinking";
import { Notice, btn } from "@/components/ui";
import { api, ok } from "@/lib/api";
import { keepDraft } from "@/lib/draft";
import { CATEGORY_LABEL, TERMINAL } from "@/lib/labels";

const EXAMPLES: Record<string, string[]> = {
  washer: ["Máy giặt Samsung báo lỗi 5C", "Máy giặt không vắt, đồ còn ướt sũng", "Máy giặt rung lắc, kêu rất to"],
  air_conditioner: ["Máy lạnh chạy nhưng không mát", "Dàn lạnh nhỏ nước xuống tường", "Máy lạnh Daikin báo lỗi U4"],
  refrigerator: ["Tủ lạnh đóng tuyết dày ở ngăn đá", "Ngăn mát không lạnh, ngăn đá vẫn lạnh", "Tủ lạnh chảy nước ra sàn"],
  television: ["Tivi có tiếng nhưng không có hình", "Tivi Samsung không vào được wifi", "Tivi tự tắt sau vài phút"],
};
const CATEGORIES = Object.keys(EXAMPLES);

/** Start a diagnosis: describe the problem, start from a photo, or pick a device and one of its common problems. */
export default function NewSessionPage() {
  const router = useRouter();
  const { recent } = useUser();
  const [message, setMessage] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null); // shown as the first message while the answer is prepared
  const input = useRef<HTMLTextAreaElement>(null);
  const unfinished = recent.find((s) => !TERMINAL.includes(s.state));

  /** With a photo the session starts empty: the user confirms what was read, then the text is sent with it in view. */
  async function start(text: string, photo?: File) {
    setError(null);
    if (!photo) setSent(text);
    try {
      const slots = category ? { category_id: category } : undefined;
      const body = photo ? undefined : { message: text, ...(slots && { slots }) };
      const created = await ok(api.POST("/sessions", { body }));
      if (photo) keepDraft({ photo, text });
      router.push(`/sessions/${created.session.session_id}`);
    } catch (e) {
      setError((e as Error).message);
      setMessage(text);
      setSent(null);
    }
  }

  if (sent !== null) {
    return (
      <div className="workspace">
        <header className="chat-head">
          <h1>
            <DeviceTile category={category} />
            <span>Phiên chẩn đoán mới</span>
          </h1>
        </header>
        <div className="chat">
          <div className="turns">
            <div className="turn">
              <p className="bubble user">{sent}</p>
              <Thinking />
            </div>
          </div>
        </div>
      </div>
    );
  }
  // Before a device is chosen: the first example of each one.
  const examples = category ? EXAMPLES[category].map((x) => [category, x]) : CATEGORIES.map((c) => [c, EXAMPLES[c][0]]);
  return (
    <div className="start">
      <header>
        <h1>{greeting()}, máy nào đang trục trặc?</h1>
        <p>Chọn máy, tả sự cố hoặc gửi ảnh. AMA dẫn bạn sửa từng bước, theo đúng tài liệu sửa chữa.</p>
      </header>
      <div className="devices" role="group" aria-label="Loại thiết bị">
        {CATEGORIES.map((c) => (
          <button
            key={c}
            type="button"
            className="device"
            data-device={c}
            aria-pressed={category === c}
            onClick={() => {
              setCategory(category === c ? null : c);
              input.current?.focus({ preventScroll: true });
            }}
          >
            <Appliance category={c} />
            <span>{CATEGORY_LABEL[c]}</span>
            {category === c && <Check size={16} strokeWidth={3} aria-hidden />}
          </button>
        ))}
      </div>
      <Composer
        tall
        inputRef={input}
        value={message}
        onChange={setMessage}
        onSubmit={() => start(message.trim())}
        onPhoto={(f) => start(message.trim(), f)}
        placeholder={category ? `${CATEGORY_LABEL[category]} bị làm sao?` : "Ví dụ: máy giặt Samsung báo lỗi 5C, nước không thoát"}
        tools={
          <label className="btn btn-secondary tool">
            <ImagePlus size={18} strokeWidth={1.9} aria-hidden />
            Gửi ảnh lỗi
            <input type="file" accept={PHOTO_TYPES} onChange={(e) => e.target.files?.[0] && start(message.trim(), e.target.files[0])} />
          </label>
        }
      />
      {error && (
        <Notice tone="danger" role="alert">
          {error}
        </Notice>
      )}
      <ul className="examples" aria-label="Câu hỏi mẫu">
        {examples.map(([c, text]) => (
          <li key={text}>
            <button type="button" className="pill" onClick={() => start(text)}>
              <DeviceTile category={c} />
              {text}
            </button>
          </li>
        ))}
      </ul>
      {unfinished && (
        <Link href={`/sessions/${unfinished.session_id}`} className="resume">
          <DeviceTile category={unfinished.slots.category_id} />
          <span>
            <small>Bạn đang sửa dở</small>
            {unfinished.title}
          </span>
          <span className={btn("secondary")}>
            Tiếp tục <ArrowRight size={16} aria-hidden />
          </span>
        </Link>
      )}
    </div>
  );
}

function greeting() {
  const h = new Date().getHours();
  return h < 11 ? "Chào buổi sáng" : h < 14 ? "Chào buổi trưa" : h < 18 ? "Chào buổi chiều" : "Chào buổi tối";
}
