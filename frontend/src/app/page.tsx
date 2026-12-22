"use client";

import { ImagePlus, Menu } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Appliance } from "@/components/Appliance";
import { Composer } from "@/components/Composer";
import { PHOTO_TYPES, photoProblem, takeFile } from "@/components/PhotoUpload";
import { useUser } from "@/components/Shell";
import { DeviceIcon } from "@/components/icons";
import { Thinking } from "@/components/Thinking";
import { IconButton, Notice, PageTitle } from "@/components/ui";
import { ApiError, api, ok } from "@/lib/api";
import { keepDraft, takeDraft, useKeepText } from "@/lib/draft";
import { CATEGORY_LABEL, shownTitle, TERMINAL } from "@/lib/labels";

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
  const { recent, refreshRecent, openMenu } = useUser();
  const [message, setMessage] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null); // shown as the first message while the answer is prepared
  const [opening, setOpening] = useState(false); // the session for a photo is being created
  const input = useRef<HTMLTextAreaElement>(null);
  const here = useRef(true);
  useKeepText("/", message);
  const unfinished = recent.find((s) => !TERMINAL.includes(s.state));

  useEffect(() => {
    here.current = true;
    const draft = takeDraft("/"); // typed before the sign-in ran out, or failed after the user left
    if (draft.text) setMessage(draft.text);
    if (draft.error) setError(draft.error);
    return () => void (here.current = false);
  }, []);

  /** With a photo the session starts empty: the user confirms what was read, then the text is sent with it in view. */
  async function start(text: string, photo?: File) {
    const problem = photo && photoProblem(photo);
    setError(problem ?? null);
    if (problem) return;
    if (photo) setOpening(true);
    else setSent(text);
    try {
      const slots = category ? { category_id: category } : undefined;
      const body = photo ? undefined : { message: text, ...(slots && { slots }) };
      const created = await ok(api.POST("/sessions", { body }));
      const page = `/sessions/${created.session.session_id}`;
      if (!here.current) return refreshRecent(); // the user went elsewhere: the answer waits in the sidebar
      if (photo) keepDraft(page, { photo, text });
      router.push(page);
    } catch (e) {
      const signedOut = e instanceof ApiError && e.status === 401;
      if (signedOut || !here.current) keepDraft("/", { text, error: signedOut ? undefined : (e as Error).message });
      setError((e as Error).message);
      setMessage(text);
      setSent(null);
      setOpening(false);
    }
  }

  if (sent !== null) {
    return (
      <div className="workspace">
        <PageTitle>Phiên chẩn đoán mới</PageTitle>
        <header className="chat-head">
          <IconButton label="Mở menu" icon={Menu} side="right" className="to-menu" onClick={openMenu} />
          <div>
            <h1>Phiên chẩn đoán mới</h1>
          </div>
        </header>
        <div className="chat">
          <div className="turns">
            <div className="turn">
              <p className="bubble user">{sent}</p>
              <Thinking />
            </div>
          </div>
          <div className="dock">
            <Composer value="" onChange={() => {}} onSubmit={() => {}} busy placeholder="Trả lời hoặc tả thêm…" />
          </div>
        </div>
      </div>
    );
  }
  // Before a machine is chosen: the first example of each one.
  const examples = category ? EXAMPLES[category] : CATEGORIES.map((c) => EXAMPLES[c][0]);
  return (
    <div className="start">
      <PageTitle>Chẩn đoán mới</PageTitle>
      <header>
        <h1>
          {greeting()}, <span>máy nào đang trục trặc?</span>
        </h1>
        <p>Chọn máy, tả sự cố hoặc gửi ảnh. AMA dẫn bạn sửa từng bước, theo đúng tài liệu sửa chữa.</p>
      </header>
      <div className="ask">
        <div className="devices" role="group" aria-label="Loại thiết bị">
          {CATEGORIES.map((c) => (
            <button
              key={c}
              type="button"
              className="device"
              aria-pressed={category === c}
              onClick={() => {
                setCategory(category === c ? null : c);
                input.current?.focus({ preventScroll: true });
              }}
            >
              <Appliance category={c} />
              <span>{CATEGORY_LABEL[c]}</span>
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
          busy={opening}
          placeholder={category ? `${CATEGORY_LABEL[category]} bị làm sao?` : "Ví dụ: máy giặt Samsung báo lỗi 5C, nước không thoát"}
          tools={
            <label className="btn btn-ghost tool">
              <ImagePlus aria-hidden />
              {opening ? "Đang mở ảnh…" : "Gửi ảnh lỗi"}
              <input type="file" accept={PHOTO_TYPES} disabled={opening} onChange={takeFile((f) => start(message.trim(), f))} />
            </label>
          }
        />
      </div>
      {error && (
        <Notice tone="danger" role="alert">
          {error}
        </Notice>
      )}
      {unfinished && (
        <Link href={`/sessions/${unfinished.session_id}`} className="resume">
          <DeviceIcon category={unfinished.slots.category_id} />
          <span>Đang sửa dở: {shownTitle(unfinished.title)}</span>
          <strong>Tiếp tục</strong>
        </Link>
      )}
      <ul className="examples" aria-label="Câu hỏi mẫu">
        {examples.map((text) => (
          <li key={text}>
            <button type="button" onClick={() => start(text)}>
              {text}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function greeting() {
  const h = new Date().getHours();
  return h < 11 ? "Chào buổi sáng" : h < 14 ? "Chào buổi trưa" : h < 18 ? "Chào buổi chiều" : "Chào buổi tối";
}
