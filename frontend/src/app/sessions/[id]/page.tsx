"use client";

import { Camera, CircleCheck, SlidersHorizontal } from "lucide-react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { Composer } from "@/components/Composer";
import { DeviceIcon, Drum } from "@/components/icons";
import { PhotoUpload } from "@/components/PhotoUpload";
import { Reply } from "@/components/Reply";
import { PageSkeleton, useUser } from "@/components/Shell";
import { SlotPicker } from "@/components/SlotPicker";
import { StateBar } from "@/components/StateBar";
import { Thinking } from "@/components/Thinking";
import { api, ok, type SessionDetail, type SlotsPatch, type Turn } from "@/lib/api";
import { slotText, TERMINAL } from "@/lib/labels";

type TurnInput = Turn["input"];

/** Diagnostic chat: questions, guided steps, warnings and citations, until a terminal state (FR-05..FR-10). */
function SessionView() {
  const { id } = useParams<{ id: string }>();
  const startWithUpload = useSearchParams().get("upload") === "1";
  const { recent, refreshRecent } = useUser();
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null); // the user's turn while the answer is prepared
  const [text, setText] = useState("");
  const [panel, setPanel] = useState<"none" | "photo" | "device">(startWithUpload ? "photo" : "none");
  const [slots, setSlots] = useState<SlotsPatch>({});
  const turns = useRef<HTMLDivElement>(null);
  const busy = pending !== null;

  useEffect(() => {
    ok(api.GET("/sessions/{session_id}", { params: { path: { session_id: id } } })).then(setSession, (e) =>
      setError(e.message),
    );
  }, [id]);
  useEffect(() => {
    // The newest turn goes to the top, so its warning is read before its steps.
    [...(turns.current?.querySelectorAll(".turn") ?? [])].at(-1)?.scrollIntoView?.({ behavior: "smooth", block: "start" });
  }, [session?.turns.length, pending]);

  async function send(input: TurnInput) {
    setPending(userText(input, session?.turns.at(-1)));
    setError(null);
    setText("");
    try {
      const turn = await ok(
        api.POST("/sessions/{session_id}/turns", { params: { path: { session_id: id } }, body: input }),
      );
      setSession((s) => s && { ...s, state: turn.reply.state, slots: turn.reply.slots, turns: [...s.turns, turn] });
      setPanel("none");
      refreshRecent();
    } catch (e) {
      setError((e as Error).message);
      if (input.message) setText(input.message);
      throw e;
    } finally {
      setPending(null);
    }
  }
  const quietly = (input: TurnInput) => send(input).catch(() => {}); // the error is on the page

  if (!session) return error ? <p className="page error">{error}</p> : <PageSkeleton />;
  const closed = TERMINAL.includes(session.state);
  const escalated = session.state === "ESCALATED" || session.state === "BLOCKED";
  const last = session.turns.at(-1);
  const title = recent.find((s) => s.session_id === id)?.title ?? session.title; // renamed as the device becomes known
  const toggle = (p: "photo" | "device") => {
    const { category_id, brand_id } = session.slots;
    setSlots({ ...(category_id && { category_id }), ...(brand_id && { brand_id }) });
    setPanel(panel === p ? "none" : p);
  };

  return (
    <div className="chat">
      <header className="chat-head">
        <h1>
          <DeviceIcon category={session.slots.category_id} size={20} />
          <span>{title}</span>
        </h1>
        <StateBar state={session.state} />
      </header>

      <div className="turns" ref={turns}>
        {session.turns.length === 0 && !busy && (
          <div className="assistant">
            <Drum />
            <p className="message">Chào bạn, hãy tả sự cố, chọn thiết bị hoặc gửi ảnh màn hình lỗi để mình bắt đầu.</p>
          </div>
        )}
        {session.turns.map((t, i) => (
          <div key={t.turn_id} className="turn">
            <p className="bubble user">{userText(t.input, session.turns[i - 1])}</p>
            <div className="assistant">
              <Drum />
              <Reply
                reply={t.reply}
                anchor={`t${t.seq}`}
                onChoice={!closed && t === last && !busy ? (c) => quietly({ choice_id: c }) : undefined}
                summaryHref={escalated && t === last ? `/sessions/${id}/summary` : undefined}
              />
            </div>
          </div>
        ))}
        {busy && (
          <div className="turn">
            <p className="bubble user">{pending}</p>
            <Thinking />
          </div>
        )}
        {closed && (
          <div className={`closed end-${session.state.toLowerCase()}`}>
            {session.state === "RESOLVED" && <CircleCheck size={20} aria-hidden />}
            <p>Phiên chẩn đoán đã kết thúc.</p>
            <Link href="/">Chẩn đoán sự cố khác</Link>
          </div>
        )}
      </div>

      {!closed && (
        <div className="dock">
          {error && <p className="error">{error}</p>}
          <Composer
            value={text}
            onChange={setText}
            onSubmit={() => quietly({ message: text.trim() })}
            busy={busy}
            placeholder="Trả lời hoặc tả thêm…"
            tools={
              <>
                <button type="button" className="tool" aria-pressed={panel === "photo"} onClick={() => toggle("photo")}>
                  <Camera size={18} aria-hidden /> <span>Ảnh lỗi</span>
                </button>
                <button type="button" className="tool" aria-pressed={panel === "device"} onClick={() => toggle("device")}>
                  <SlidersHorizontal size={18} aria-hidden /> <span>Thiết bị</span>
                </button>
              </>
            }
            panel={
              panel === "photo" ? (
                <PhotoUpload sessionId={id} onConfirm={(confirmed_slots, upload_id) => send({ confirmed_slots, upload_id })} />
              ) : panel === "device" ? (
                <>
                  <SlotPicker value={slots} onChange={setSlots} />
                  <button
                    type="button"
                    disabled={busy || Object.keys(slots).length === 0}
                    onClick={() => quietly({ confirmed_slots: slots })}
                  >
                    Xác nhận thiết bị
                  </button>
                </>
              ) : undefined
            }
          />
          <p className="fineprint">Có khói, lửa hoặc mùi khét: ngắt điện, gọi 114.</p>
        </div>
      )}
    </div>
  );
}

/** What the user did in a turn, as text: the message, the choice label, or the confirmed slots. */
function userText(input: TurnInput, previous?: Turn): string {
  if (input.message) return input.message;
  if (input.choice_id) {
    return previous?.reply.choices?.find((c) => c.id === input.choice_id)?.label ?? input.choice_id;
  }
  return `${input.upload_id ? "Xác nhận từ ảnh" : "Xác nhận"}: ${slotText(input.confirmed_slots ?? {})}`;
}

export default function SessionPage() {
  return (
    <Suspense>
      <SessionView />
    </Suspense>
  );
}
