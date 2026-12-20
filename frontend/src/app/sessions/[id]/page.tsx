"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState, type FormEvent } from "react";
import { PhotoUpload } from "@/components/PhotoUpload";
import { Reply } from "@/components/Reply";
import { SlotPicker } from "@/components/SlotPicker";
import { StateBar } from "@/components/StateBar";
import { api, ok, type SessionDetail, type SlotsPatch, type Turn } from "@/lib/api";
import { SLOT_LABEL, TERMINAL } from "@/lib/labels";

type TurnInput = Turn["input"];

/** Diagnostic chat: questions, guided steps, warnings and citations, until a terminal state (FR-05..FR-10). */
function SessionView() {
  const { id } = useParams<{ id: string }>();
  const startWithUpload = useSearchParams().get("upload") === "1";
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [text, setText] = useState("");
  const [panel, setPanel] = useState<"none" | "photo" | "device">(startWithUpload ? "photo" : "none");
  const [slots, setSlots] = useState<SlotsPatch>({});
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    ok(api.GET("/sessions/{session_id}", { params: { path: { session_id: id } } })).then(setSession, (e) =>
      setError(e.message),
    );
  }, [id]);
  useEffect(() => {
    end.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [session?.turns.length]);

  async function send(input: TurnInput) {
    setBusy(true);
    setError(null);
    try {
      const turn = await ok(
        api.POST("/sessions/{session_id}/turns", { params: { path: { session_id: id } }, body: input }),
      );
      setSession((s) =>
        s && { ...s, state: turn.reply.state, slots: turn.reply.slots, turns: [...s.turns, turn] },
      );
      setPanel("none");
      setText("");
    } catch (e) {
      setError((e as Error).message);
      throw e;
    } finally {
      setBusy(false);
    }
  }
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (text.trim()) send({ message: text.trim() }).catch(() => {});
  };

  if (!session) return <p className={error ? "error" : "muted"}>{error ?? "Đang tải…"}</p>;
  const closed = TERMINAL.includes(session.state);
  const escalated = session.state === "ESCALATED" || session.state === "BLOCKED";
  const last = session.turns.at(-1);

  return (
    <section className="session">
      <h1>{session.title}</h1>
      <StateBar state={session.state} />

      <div className="turns">
        {session.turns.length === 0 && (
          <p className="muted">Hãy mô tả sự cố, chọn thiết bị hoặc tải ảnh màn hình lỗi để bắt đầu.</p>
        )}
        {session.turns.map((t, i) => (
          <div key={t.turn_id} className="turn">
            <p className="bubble user">{userText(t.input, session.turns[i - 1])}</p>
            <div className="bubble assistant">
              <Reply
                reply={t.reply}
                anchor={`t${t.seq}`}
                onChoice={!closed && t === last && !busy ? (c) => send({ choice_id: c }).catch(() => {}) : undefined}
                summaryHref={escalated && t === last ? `/sessions/${id}/summary` : undefined}
              />
            </div>
          </div>
        ))}
        <div ref={end} />
      </div>

      {error && <p className="error">{error}</p>}
      {closed ? (
        <div className="closed">
          <p>Phiên chẩn đoán đã kết thúc.</p>
          <div className="row">
            {escalated && <Link href={`/sessions/${id}/summary`}>Tóm tắt cho kỹ thuật viên</Link>}
            <Link href="/">Chẩn đoán sự cố khác</Link>
          </div>
        </div>
      ) : (
        <>
          <form className="composer" onSubmit={submit}>
            <textarea
              aria-label="Tin nhắn"
              placeholder="Trả lời hoặc mô tả thêm…"
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={2}
              maxLength={2000}
              disabled={busy}
            />
            <button type="submit" disabled={busy || !text.trim()}>
              Gửi
            </button>
          </form>
          <div className="row tools">
            <button type="button" className="secondary" onClick={() => setPanel(panel === "photo" ? "none" : "photo")}>
              📷 Ảnh màn hình lỗi
            </button>
            <button type="button" className="secondary" onClick={() => setPanel(panel === "device" ? "none" : "device")}>
              Chọn / sửa thiết bị
            </button>
          </div>
          {panel === "photo" && (
            <PhotoUpload
              sessionId={id}
              onConfirm={(confirmed_slots, upload_id) => send({ confirmed_slots, upload_id })}
            />
          )}
          {panel === "device" && (
            <div className="card">
              <SlotPicker value={slots} onChange={setSlots} />
              <button
                type="button"
                disabled={busy || Object.keys(slots).length === 0}
                onClick={() => send({ confirmed_slots: slots }).catch(() => {})}
              >
                Xác nhận thiết bị
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}

/** What the user did in a turn, as text: the message, the choice label, or the confirmed slots. */
function userText(input: TurnInput, previous?: Turn): string {
  if (input.message) return input.message;
  if (input.choice_id) {
    return previous?.reply.choices?.find((c) => c.id === input.choice_id)?.label ?? input.choice_id;
  }
  const parts = Object.entries(input.confirmed_slots ?? {}).map(
    ([k, v]) => `${SLOT_LABEL[k as keyof typeof SLOT_LABEL]}: ${Array.isArray(v) ? v.join(", ") : v}`,
  );
  return `${input.upload_id ? "Xác nhận từ ảnh" : "Xác nhận"} — ${parts.join("; ")}`;
}

export default function SessionPage() {
  return (
    <Suspense>
      <SessionView />
    </Suspense>
  );
}
