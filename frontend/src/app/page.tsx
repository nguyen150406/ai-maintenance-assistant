"use client";

import { Camera } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Composer } from "@/components/Composer";
import { DeviceIcon, Drum } from "@/components/icons";
import { Thinking } from "@/components/Thinking";
import { api, ok } from "@/lib/api";
import { CATEGORY_LABEL } from "@/lib/labels";

const EXAMPLES: Record<string, string[]> = {
  washer: ["Máy giặt Samsung báo lỗi 5C", "Máy giặt không vắt, đồ còn ướt sũng", "Máy giặt rung lắc, kêu rất to"],
  air_conditioner: ["Máy lạnh chạy nhưng không mát", "Dàn lạnh nhỏ nước xuống tường", "Máy lạnh Daikin báo lỗi U4"],
  refrigerator: ["Tủ lạnh đóng tuyết dày ở ngăn đá", "Ngăn mát không lạnh, ngăn đá vẫn lạnh", "Tủ lạnh chảy nước ra sàn"],
  television: ["Tivi có tiếng nhưng không có hình", "Tivi Samsung không vào được wifi", "Tivi tự tắt sau vài phút"],
};
const CATEGORIES = Object.keys(EXAMPLES);

/** Start a diagnosis: describe the problem, optionally pick the device, or start from a photo. */
export default function NewSessionPage() {
  const router = useRouter();
  const [message, setMessage] = useState("");
  const [category, setCategory] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null); // shown as the first bubble while the answer is prepared
  const input = useRef<HTMLTextAreaElement>(null);

  async function start(text: string, withPhoto = false) {
    setError(null);
    if (!withPhoto) setSent(text);
    try {
      const slots = category ? { category_id: category } : undefined;
      const body = withPhoto ? undefined : { message: text, ...(slots && { slots }) };
      const created = await ok(api.POST("/sessions", { body }));
      router.push(`/sessions/${created.session.session_id}${withPhoto ? "?upload=1" : ""}`);
    } catch (e) {
      setError((e as Error).message);
      setMessage(text);
      setSent(null);
    }
  }

  if (sent !== null) {
    return (
      <div className="chat">
        <div className="turns">
          <p className="bubble user">{sent}</p>
          <Thinking />
        </div>
      </div>
    );
  }
  const examples = category ? EXAMPLES[category] : CATEGORIES.map((c) => EXAMPLES[c][0]);
  return (
    <div className="start">
      <Drum size={52} />
      <h1>Thiết bị của bạn gặp vấn đề gì?</h1>
      <p className="lede">Mình hướng dẫn từng bước an toàn, có dẫn nguồn, và báo ngay khi cần gọi thợ.</p>
      <div className="devices" role="group" aria-label="Loại thiết bị">
        {CATEGORIES.map((c) => (
          <button
            key={c}
            type="button"
            aria-pressed={category === c}
            onClick={() => {
              setCategory(category === c ? null : c);
              input.current?.focus();
            }}
          >
            <DeviceIcon category={c} size={22} />
            {CATEGORY_LABEL[c]}
          </button>
        ))}
      </div>
      <Composer
        inputRef={input}
        value={message}
        onChange={setMessage}
        onSubmit={() => start(message.trim())}
        placeholder="Ví dụ: máy giặt không vắt, màn hình báo 5C"
        tools={
          <button type="button" className="tool" onClick={() => start(message, true)}>
            <Camera size={18} aria-hidden /> Ảnh màn hình lỗi
          </button>
        }
      />
      {error && <p className="error">{error}</p>}
      <ul className="examples" aria-label="Câu hỏi mẫu">
        {examples.map((x, i) => (
          <li key={x}>
            <button type="button" onClick={() => start(x)}>
              <DeviceIcon category={category ?? CATEGORIES[i]} />
              {x}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
