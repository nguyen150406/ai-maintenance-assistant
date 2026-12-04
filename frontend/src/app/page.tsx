"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { SlotPicker } from "@/components/SlotPicker";
import { api, ok, type SlotsPatch } from "@/lib/api";

/** Start a diagnosis: describe the problem, optionally pick the device, or start from a photo. */
export default function NewSessionPage() {
  const router = useRouter();
  const [message, setMessage] = useState("");
  const [slots, setSlots] = useState<SlotsPatch>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function start(withPhoto: boolean) {
    setBusy(true);
    setError(null);
    try {
      const body = withPhoto
        ? undefined
        : { ...(message.trim() && { message: message.trim() }), ...(Object.keys(slots).length && { slots }) };
      const created = await ok(api.POST("/sessions", { body }));
      router.push(`/sessions/${created.session.session_id}${withPhoto ? "?upload=1" : ""}`);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }
  const submit = (e: FormEvent) => {
    e.preventDefault();
    start(false);
  };

  return (
    <section className="card">
      <h1>Thiết bị của bạn gặp vấn đề gì?</h1>
      <p className="muted">
        Mô tả bằng lời của bạn, ví dụ: “Máy giặt Samsung không vắt, màn hình báo 5C”. Hệ thống chỉ hướng dẫn các
        bước an toàn bạn tự làm được và luôn dẫn nguồn tài liệu.
      </p>
      <form onSubmit={submit}>
        <label>
          Mô tả sự cố
          <textarea value={message} onChange={(e) => setMessage(e.target.value)} rows={3} maxLength={2000} />
        </label>
        <details>
          <summary>Chọn thiết bị (không bắt buộc)</summary>
          <SlotPicker value={slots} onChange={setSlots} />
        </details>
        {error && <p className="error">{error}</p>}
        <div className="row">
          <button type="submit" disabled={busy || (!message.trim() && Object.keys(slots).length === 0)}>
            Bắt đầu chẩn đoán
          </button>
          <button type="button" className="secondary" disabled={busy} onClick={() => start(true)}>
            📷 Bắt đầu bằng ảnh màn hình lỗi
          </button>
        </div>
      </form>
    </section>
  );
}
