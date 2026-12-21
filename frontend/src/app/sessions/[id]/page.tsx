"use client";

import { FileText, ImagePlus, Menu, SearchX, SlidersHorizontal, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { CasePanel } from "@/components/CasePanel";
import { Composer } from "@/components/Composer";
import { DeviceTile } from "@/components/Appliance";
import { PhotoUpload } from "@/components/PhotoUpload";
import { Reply } from "@/components/Reply";
import { PageSkeleton, useUser } from "@/components/Shell";
import { SlotPicker } from "@/components/SlotPicker";
import { StateBar } from "@/components/StateBar";
import { Thinking } from "@/components/Thinking";
import { Button, Dialog, EmptyState, IconButton, btn } from "@/components/ui";
import { api, ok, type SessionDetail, type SlotsPatch, type Turn } from "@/lib/api";
import { caseOf, outcomeOf } from "@/lib/case";
import { keepDraft, readDraft } from "@/lib/draft";
import { slotText, TERMINAL } from "@/lib/labels";

type TurnInput = Turn["input"];

/** Diagnostic workspace: the conversation (questions, steps, warnings, sources) and the case file beside it,
 *  until a terminal state (FR-05..FR-10). */
export default function SessionPage() {
  const { id } = useParams<{ id: string }>();
  const { recent, refreshRecent, openMenu } = useUser();
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<TurnInput | null>(null); // the user's turn while the answer is prepared
  const [text, setText] = useState("");
  const [panel, setPanel] = useState<"none" | "photo" | "device">("none");
  const [photo, setPhoto] = useState<File | null>(null);
  const [slots, setSlots] = useState<SlotsPatch>({});
  const [caseOpen, setCaseOpen] = useState(false);
  const turns = useRef<HTMLDivElement>(null);
  const busy = pending !== null;

  useEffect(() => {
    ok(api.GET("/sessions/{session_id}", { params: { path: { session_id: id } } })).then(setSession, (e) =>
      setError(e.message),
    );
    const draft = readDraft(); // photo and text brought from the start page
    if (draft.photo) {
      takePhoto(draft.photo);
      setText(draft.text ?? "");
      keepDraft({});
    }
  }, [id]);
  useEffect(() => {
    // The newest turn goes to the top, so its warning is read before its steps.
    [...(turns.current?.querySelectorAll(".turn") ?? [])].at(-1)?.scrollIntoView?.({ behavior: "smooth", block: "start" });
  }, [session?.turns.length, pending]);
  const data = useMemo(() => session && caseOf(session, pending), [session, pending]);

  function takePhoto(f: File) {
    setPhoto(f);
    setPanel("photo");
  }
  async function send(input: TurnInput) {
    setPending(input);
    setError(null);
    if (input.message) setText("");
    try {
      const turn = await ok(
        api.POST("/sessions/{session_id}/turns", { params: { path: { session_id: id } }, body: input }),
      );
      setSession((s) => s && { ...s, state: turn.reply.state, slots: turn.reply.slots, turns: [...s.turns, turn] });
      setPanel("none");
      setPhoto(null);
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

  if (!session || !data) {
    if (!error) return <PageSkeleton />;
    return (
      <EmptyState icon={SearchX} title="Không mở được phiên này" action={<Link href="/sessions" className={btn()}>Về lịch sử chẩn đoán</Link>}>
        {error}
      </EmptyState>
    );
  }
  const closed = TERMINAL.includes(session.state);
  const escalated = session.state === "ESCALATED" || session.state === "BLOCKED";
  const last = session.turns.length - 1;
  const title = recent.find((s) => s.session_id === id)?.title ?? session.title; // renamed as the device becomes known
  const toggle = (p: "photo" | "device") => {
    const { category_id, brand_id, model_id, error_code_id } = session.slots;
    setSlots({ ...(category_id && { category_id }), ...(brand_id && { brand_id }), ...(model_id && { model_id }), ...(error_code_id && { error_code_id }) });
    setPhoto(null);
    setPanel(panel === p ? "none" : p);
  };
  const editDevice = closed
    ? undefined
    : () => {
        setCaseOpen(false);
        if (panel !== "device") toggle("device");
      };
  const hasCase = Boolean(session.slots.category_id || session.slots.brand_id || session.slots.error_code_id || data.steps.length);

  return (
    <div className="workspace">
      <header className="chat-head">
        <IconButton label="Mở menu" icon={Menu} side="right" className="to-menu" onClick={openMenu} />
        <h1>
          <DeviceTile category={session.slots.category_id} />
          <span>{title}</span>
        </h1>
        <StateBar state={session.state} />
        {hasCase && (
          <IconButton label="Hồ sơ chẩn đoán" icon={FileText} side="left" className="to-case" onClick={() => setCaseOpen(true)} />
        )}
      </header>

      <div className="chat">
        <div className="turns" ref={turns} role="log" aria-label="Cuộc chẩn đoán">
          {session.turns.length === 0 && !busy && panel !== "photo" && (
            <p className="message lead">Hãy tả sự cố, chọn thiết bị hoặc gửi ảnh màn hình lỗi để bắt đầu.</p>
          )}
          {session.turns.map((t, i) => (
            <div key={t.turn_id} className="turn">
              {!isStepResult(t.input, session.turns[i - 1]) && <p className="bubble user">{userText(t.input, session.turns[i - 1])}</p>}
              <Reply
                reply={t.reply}
                anchor={`t${t.seq}`}
                onChoice={!closed && i === last && !busy ? (c) => quietly({ choice_id: c }) : undefined}
                outcome={outcomeOf(session.turns, i, pending, closed)}
                steps={i === last && closed ? data.steps : undefined}
                summaryHref={escalated && i === last ? `/sessions/${id}/summary` : undefined}
              />
            </div>
          ))}
          {pending && (
            <div className="turn">
              {!isStepResult(pending, session.turns[last]) && <p className="bubble user">{userText(pending, session.turns[last])}</p>}
              <Thinking />
            </div>
          )}
          {closed && (
            <div className="closed">
              <p>Phiên chẩn đoán đã kết thúc.</p>
              <Link href="/" className={btn()}>
                Chẩn đoán sự cố khác
              </Link>
            </div>
          )}
        </div>

        {!closed && (
          <div className="dock">
            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
            <Composer
              value={text}
              onChange={setText}
              onSubmit={() => quietly({ message: text.trim() })}
              onPhoto={takePhoto}
              busy={busy}
              placeholder="Trả lời hoặc tả thêm…"
              tools={
                <>
                  <Button variant="ghost" className="tool" aria-label="Ảnh lỗi" aria-pressed={panel === "photo"} onClick={() => toggle("photo")}>
                    <ImagePlus size={18} strokeWidth={1.75} aria-hidden /> <span>Ảnh lỗi</span>
                  </Button>
                  <Button variant="ghost" className="tool" aria-label="Thiết bị" aria-pressed={panel === "device"} onClick={() => toggle("device")}>
                    <SlidersHorizontal size={18} strokeWidth={1.75} aria-hidden /> <span>Thiết bị</span>
                  </Button>
                </>
              }
              panel={
                panel === "none" ? undefined : (
                  <>
                    <div className="panel-head">
                      <h2>{panel === "photo" ? "Ảnh lỗi" : "Thông tin thiết bị"}</h2>
                      <IconButton label="Đóng" icon={X} side="left" onClick={() => setPanel("none")} />
                    </div>
                    {panel === "photo" ? (
                      <PhotoUpload sessionId={id} photo={photo} onConfirm={(confirmed_slots, upload_id) => send({ confirmed_slots, upload_id })} />
                    ) : (
                      <>
                        <SlotPicker value={slots} onChange={setSlots} />
                        <Button
                          variant="primary"
                          disabled={busy || Object.keys(slots).length === 0}
                          onClick={() => quietly({ confirmed_slots: slots })}
                        >
                          Xác nhận thiết bị
                        </Button>
                      </>
                    )}
                  </>
                )
              }
            />
          </div>
        )}
      </div>

      {hasCase && (
        <aside className="case-side" aria-label="Hồ sơ chẩn đoán">
          <CasePanel slots={session.slots} data={data} onEdit={editDevice} />
        </aside>
      )}
      <Dialog sheet open={caseOpen} onClose={() => setCaseOpen(false)} title="Hồ sơ chẩn đoán">
        <CasePanel slots={session.slots} data={data} onEdit={editDevice} />
      </Dialog>
    </div>
  );
}

/** "Fixed" and "not yet" are shown on the step they answer, not as a message of their own. */
const isStepResult = (input: TurnInput, previous?: Turn) =>
  Boolean(previous?.reply.step) && (input.choice_id === "resolved" || input.choice_id === "not_resolved");

/** What the user did in a turn, as text: the message, the choice label, or the confirmed slots. */
function userText(input: TurnInput, previous?: Turn): string {
  if (input.message) return input.message;
  if (input.choice_id) {
    return previous?.reply.choices?.find((c) => c.id === input.choice_id)?.label ?? input.choice_id;
  }
  return `${input.upload_id ? "Xác nhận từ ảnh" : "Xác nhận"}: ${slotText(input.confirmed_slots ?? {})}`;
}
