"use client";

import { ArrowRight, ImagePlus } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Composer } from "@/components/Composer";
import { DeviceIcon, Dial } from "@/components/icons";
import { PHOTO_TYPES } from "@/components/PhotoUpload";
import { useUser } from "@/components/Shell";
import { Thinking } from "@/components/Thinking";
import { Notice, Tabs } from "@/components/ui";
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
            <DeviceIcon category={category} size={19} />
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
        <Dial size={56} at={(category ? [0, 1, 3, 4][CATEGORIES.indexOf(category)] : 2) as 0} />
        <h1>Thiết bị của bạn đang gặp vấn đề gì?</h1>
        <p>Mô tả sự cố hoặc gửi ảnh. AMA tìm nguyên nhân trong tài liệu sửa chữa và chỉ bạn từng bước an toàn.</p>
      </header>
      <Composer
        tall
        inputRef={input}
        value={message}
        onChange={setMessage}
        onSubmit={() => start(message.trim())}
        onPhoto={(f) => start(message.trim(), f)}
        placeholder={category ? `${CATEGORY_LABEL[category]} bị làm sao?` : "Ví dụ: máy giặt Samsung báo lỗi 5C, nước không thoát"}
        tools={
          <label className="btn btn-ghost tool">
            <ImagePlus size={18} strokeWidth={1.75} aria-hidden />
            Thêm ảnh lỗi
            <input type="file" accept={PHOTO_TYPES} onChange={(e) => e.target.files?.[0] && start(message.trim(), e.target.files[0])} />
          </label>
        }
      />
      {error && (
        <Notice tone="danger" role="alert">
          {error}
        </Notice>
      )}
      <section className="common">
        <h2 className="sr-only">Sự cố thường gặp</h2>
        <Tabs
          label="Loại thiết bị"
          items={CATEGORIES.map((c) => ({ id: c, label: CATEGORY_LABEL[c], icon: <DeviceIcon category={c} /> }))}
          value={category}
          onChange={(c) => {
            setCategory(category === c ? null : c);
            input.current?.focus({ preventScroll: true });
          }}
        />
        <ul className="examples" aria-label="Câu hỏi mẫu">
          {examples.map(([c, text]) => (
            <li key={text}>
              <button type="button" onClick={() => start(text)}>
                {!category && <DeviceIcon category={c} size={17} strokeWidth={1.6} />}
                <span>{text}</span>
                <ArrowRight size={16} aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      </section>
      {unfinished && (
        <Link href={`/sessions/${unfinished.session_id}`} className="resume">
          <span>
            <small>Đang làm dở</small>
            {unfinished.title}
          </span>
          Tiếp tục <ArrowRight size={16} aria-hidden />
        </Link>
      )}
    </div>
  );
}
